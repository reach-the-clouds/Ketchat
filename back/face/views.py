from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils import timezone
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.http import FileResponse, Http404
from django.conf import settings
import os

from .models import FaceData, ContentStorage
from social.models import Friendship
from .serializers import (
    FaceDataSerializer,
    FaceDataListSerializer,
    FaceRegisterSerializer,
    FaceVerifySerializer,
    FaceComparisonSerializer,
    ContentStorageSerializer
)
from .utils import face_service
from .liveness import liveness_detector


class FaceDataViewSet(viewsets.ModelViewSet):
    """人脸数据管理 ViewSet"""
    
    queryset = FaceData.objects.all()
    serializer_class = FaceDataSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """只返回当前用户的人脸数据"""
        if self.request.user.is_authenticated:
            # 管理员可以看到所有人脸数据
            if hasattr(self.request.user, 'role') and self.request.user.role == 'admin':
                return FaceData.objects.all().select_related('user', 'user__profile')
            # 普通用户只能看到自己的
            return FaceData.objects.filter(user=self.request.user).select_related('user', 'user__profile')
        return FaceData.objects.none()
    
    def get_serializer_class(self):
        """根据 action 选择不同的序列化器"""
        if self.action == 'list':
            return FaceDataListSerializer
        return FaceDataSerializer

    def destroy(self, request, *args, **kwargs):
        """删除人脸数据并清理关联的内容存储"""
        instance = self.get_object()
        if instance.user != request.user and not (
            hasattr(request.user, 'role') and request.user.role == 'admin'
        ):
            return Response({'error': '您无权删除该人脸数据'}, status=status.HTTP_403_FORBIDDEN)

        try:
            # 删除关联的图片与编码存储
            try:
                ContentStorage.objects.filter(
                    reference_table='face_data', reference_id=instance.id,
                    content_type__in=['face_image', 'face_encoding']
                ).delete()
            except Exception:
                pass

            self.perform_destroy(instance)
            return Response({'message': '人脸数据已删除'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': f'删除失败: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_face_encoding_string(self, face_data):
        """从 ContentStorage 获取人脸编码字符串"""
        if not face_data.face_encoding:
            return None
        
        try:
            storage_id = int(face_data.face_encoding)
            storage = ContentStorage.objects.get(id=storage_id)
            return storage.content
        except (ValueError, ContentStorage.DoesNotExist):
            # 兼容旧数据：如果不是ID，直接返回（可能是旧格式的编码字符串）
            return face_data.face_encoding
    
    @action(detail=False, methods=['post'], url_path='register')
    def register_face(self, request):
        """
        注册/更新人脸（一个账号只能有一个人脸）
        POST /api/face/data/register/
        
        Body:
        - face_image: 人脸图片文件
        """
        serializer = FaceRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # 检查人脸识别服务是否可用
        if not face_service.is_available():
            return Response(
                {'error': '人脸识别服务不可用，请联系管理员'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        face_image_file = serializer.validated_data['face_image']
        
        # 加载图片
        image = face_service.load_image_from_file(face_image_file)
        if image is None:
            return Response(
                {'error': '无法加载图片，请确保上传的是有效的图片文件'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 检测人脸
        face_locations = face_service.detect_faces(image)
        if not face_locations:
            return Response(
                {'error': '图片中未检测到人脸，请上传包含清晰人脸的图片'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if len(face_locations) > 1:
            return Response(
                {'error': f'检测到 {len(face_locations)} 个人脸，请上传只包含一个人脸的图片'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 提取人脸特征
        face_encoding = face_service.get_face_encoding(image)
        if face_encoding is None:
            return Response(
                {'error': '提取人脸特征失败，请重试'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 检查该人脸是否已被其他用户注册
        all_faces = FaceData.objects.exclude(user=request.user).select_related('user')
        if all_faces.exists():
            known_encodings = []
            for face in all_faces:
                encoding_str = self._get_face_encoding_string(face)
                if encoding_str:
                    known_encodings.append({
                        'id': face.id,
                        'user_id': face.user.id,
                        'username': face.user.username,
                        'encoding': encoding_str
                    })
            match = face_service.find_matching_face(image, known_encodings, threshold=0.5)
            if match:
                return Response(
                    {'error': f'该人脸已被用户 {match["username"]} 注册，一个人脸只能绑定一个账户'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # 将特征向量转换为字符串
        encoding_str = face_service.encoding_to_string(face_encoding)

        # 读取图片二进制数据
        face_image_file.seek(0)
        image_binary = face_image_file.read()
        file_size = len(image_binary)

        # 确定MIME类型
        mime_type = 'image/jpeg'
        if face_image_file.name:
            if face_image_file.name.lower().endswith('.png'):
                mime_type = 'image/png'
            elif face_image_file.name.lower().endswith('.gif'):
                mime_type = 'image/gif'
        elif hasattr(face_image_file, 'content_type'):
            mime_type = face_image_file.content_type

        # 检查用户是否已有人脸数据
        existing_face = FaceData.objects.filter(user=request.user).first()

        if existing_face:
            # 保存/更新图片到 content_storage
            image_storage, _ = ContentStorage.objects.update_or_create(
                content_type='face_image',
                reference_table='face_data',
                reference_id=existing_face.id,
                defaults={
                    'binary_content': image_binary,
                    'file_size': file_size,
                    'mime_type': mime_type
                }
            )
            # 保存/更新编码数据到 content_storage
            encoding_storage, _ = ContentStorage.objects.update_or_create(
                content_type='face_encoding',
                reference_table='face_data',
                reference_id=existing_face.id,
                defaults={
                    'content': encoding_str
                }
            )
            # 更新现有人脸数据
            existing_face.face_image_url = str(image_storage.id)
            existing_face.face_encoding = str(encoding_storage.id)
            existing_face.registered_at = timezone.now()
            existing_face.save()

            result_serializer = FaceDataSerializer(existing_face)
            return Response({
                'message': '人脸更新成功',
                'data': result_serializer.data
            }, status=status.HTTP_200_OK)
        else:
            # 创建新的人脸数据
            face_data = FaceData.objects.create(
                user=request.user,
                face_image_url='',
                face_encoding='',
                is_primary=True
            )
            image_storage = ContentStorage.objects.create(
                content_type='face_image',
                reference_table='face_data',
                reference_id=face_data.id,
                binary_content=image_binary,
                file_size=file_size,
                mime_type=mime_type
            )
            encoding_storage = ContentStorage.objects.create(
                content_type='face_encoding',
                reference_table='face_data',
                reference_id=face_data.id,
                content=encoding_str
            )
            face_data.face_image_url = str(image_storage.id)
            face_data.face_encoding = str(encoding_storage.id)
            face_data.save()

            result_serializer = FaceDataSerializer(face_data)
            return Response({
                'message': '人脸激活成功',
                'data': result_serializer.data
            }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='liveness')
    def liveness(self, request):
        face_image_file = request.FILES.get('face_image') or request.data.get('face_image')
        try:
            threshold = float(request.data.get('threshold', 0.6))
        except Exception:
            threshold = 0.6

        if not face_image_file:
            return Response({'error': '缺少 face_image'}, status=status.HTTP_400_BAD_REQUEST)

        if not face_service.is_available():
            return Response({'error': '人脸识别服务不可用'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        image = face_service.load_image_from_file(face_image_file)
        if image is None:
            return Response({'error': '无法加载图片'}, status=status.HTTP_400_BAD_REQUEST)

        result = liveness_detector.analyze_frame(image)
        ok = bool(result.get('liveness_score', 0) >= threshold)
        return Response({
            'ok': ok,
            'threshold': threshold,
            'result': result
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'], url_path='verify')
    def verify_face(self, request):
        """
        验证人脸（识别是哪个用户）
        POST /api/face/verify/
        
        Body:
        - face_image: 待识别的人脸图片
        - threshold: 识别阈值（可选，默认0.6）
        """
        serializer = FaceVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # 检查人脸识别服务是否可用
        if not face_service.is_available():
            return Response(
                {'error': '人脸识别服务不可用'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        face_image_file = serializer.validated_data['face_image']
        threshold = serializer.validated_data['threshold']
        
        # 加载图片
        image = face_service.load_image_from_file(face_image_file)
        if image is None:
            return Response(
                {'error': '无法加载图片'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 仅在“好友范围”内搜索，避免识别陌生人
        friend_pairs = Friendship.objects.filter(
            Q(user=request.user, status='accepted') | Q(friend=request.user, status='accepted')
        ).values_list('user_id', 'friend_id')
        friends = set()
        for u_id, f_id in friend_pairs:
            friends.add(u_id)
            friends.add(f_id)
        friends.discard(request.user.id)

        if not friends:
            return Response(
                {'error': '暂无可搜索的好友'},
                status=status.HTTP_404_NOT_FOUND
            )

        all_faces = FaceData.objects.filter(
            user_id__in=friends,
            user__is_active=True
        ).select_related('user', 'user__profile')
        if not all_faces.exists():
            return Response(
                {'error': '好友中暂无已注册的人脸'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # 准备已知人脸编码列表
        known_encodings = []
        allowed_user_ids = set()
        try:
            from users.models import UserProfile
            from face.models import ContentStorage as CS
            import json
            profiles = UserProfile.objects.filter(user_id__in=friends)
            for p in profiles:
                storage = CS.objects.filter(content_type='privacy_settings', reference_table='user_profile', reference_id=p.id).first()
                allow = False
                if storage and storage.content:
                    try:
                        data = json.loads(storage.content)
                        allow = bool(data.get('allow_face_tag', False))
                    except Exception:
                        allow = False
                if allow:
                    allowed_user_ids.add(p.user_id)
        except Exception:
            allowed_user_ids = set()
        for face in all_faces:
            if face.user.id not in allowed_user_ids:
                continue
            encoding_str = self._get_face_encoding_string(face)
            if encoding_str:
                known_encodings.append({
                    'id': face.id,
                    'user_id': face.user.id,
                    'username': face.user.username,
                    'encoding': encoding_str
                })
        
        # 查找匹配的人脸
        # 逐步放宽阈值进行匹配，提高鲁棒性
        match = None
        for t in [threshold, min(threshold + 0.1, 0.9), 0.6]:
            match = face_service.find_matching_face(image, known_encodings, t)
            if match:
                break
        
        if match:
            # 更新最后识别时间
            face_data = FaceData.objects.get(id=match['id'])
            face_data.last_verified = timezone.now()
            face_data.save()
            
            # 获取用户详细信息
            user = face_data.user
            user_info = {
                'user_id': user.id,
                'username': user.username,
                'email': user.email,
            }
            
            # 如果有 profile，添加更多信息（avatar_url 由存储ID拼接生成）
            if hasattr(user, 'profile'):
                avatar_url = None
                storage_id = getattr(user.profile, 'avatar_storage_id', None)
                if storage_id:
                    avatar_url = f"/api/users/avatar/{storage_id}/"
                user_info.update({
                    'nickname': getattr(user.profile, 'nickname', None),
                    'avatar_url': avatar_url,
                    'bio': getattr(user.profile, 'bio', None),
                })
            
            response_data = {
                'matched': True,
                'similarity': match['similarity'],
                'distance': match['distance'],
                'message': f"识别成功：{user.username}"
            }
            response_data.update(user_info)
            
            return Response(response_data)
        else:
            return Response({
                'matched': False,
                'message': '未找到匹配的人脸，请尝试更清晰的正面照片或调低阈值'
            })

    @action(detail=False, methods=['post'], url_path='tag-friends', parser_classes=[MultiPartParser, FormParser])
    def tag_friends(self, request):
        if not face_service.is_available():
            return Response({'error': '人脸识别服务不可用'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        image_file = request.FILES.get('image') or request.FILES.get('face_image')
        try:
            threshold = float(request.data.get('threshold', 0.6))
        except Exception:
            threshold = 0.6
        if not image_file:
            return Response({'error': '请上传图片'}, status=status.HTTP_400_BAD_REQUEST)
        image = face_service.load_image_from_file(image_file)
        if image is None:
            return Response({'error': '无法加载图片'}, status=status.HTTP_400_BAD_REQUEST)
        friend_pairs = Friendship.objects.filter(
            Q(user=request.user, status='accepted') | Q(friend=request.user, status='accepted')
        ).values_list('user_id', 'friend_id')
        friends = set()
        for u_id, f_id in friend_pairs:
            friends.add(u_id)
            friends.add(f_id)
        friends.discard(request.user.id)
        all_faces = FaceData.objects.filter(user_id__in=friends, user__is_active=True).select_related('user', 'user__profile')
        known_list = []
        allowed_user_ids = set()
        try:
            from users.models import UserProfile
            from face.models import ContentStorage as CS
            import json
            profiles = UserProfile.objects.filter(user_id__in=friends)
            for p in profiles:
                storage = CS.objects.filter(content_type='privacy_settings', reference_table='user_profile', reference_id=p.id).first()
                allow = False
                if storage and storage.content:
                    try:
                        data = json.loads(storage.content)
                        allow = bool(data.get('allow_face_tag', False))
                    except Exception:
                        allow = False
                if allow:
                    allowed_user_ids.add(p.user_id)
        except Exception:
            allowed_user_ids = set()
        for face in all_faces:
            if face.user.id not in allowed_user_ids:
                continue
            enc_str = self._get_face_encoding_string(face)
            if enc_str:
                known_list.append({'face': face, 'encoding': face_service.string_to_encoding(enc_str)})
        encodings = face_service.get_face_encodings(image)
        suggestions = {}
        for enc in encodings:
            best = None
            best_distance = float('inf')
            for item in known_list:
                d = face_service.face_distance(item['encoding'], enc)
                if d < threshold and d < best_distance:
                    best_distance = d
                    best = item['face']
            if best:
                u = best.user
                uid = u.id
                if uid not in suggestions:
                    avatar_url = None
                    if hasattr(u, 'profile') and getattr(u.profile, 'avatar_storage_id', None):
                        avatar_url = f"/api/users/avatar/{u.profile.avatar_storage_id}/"
                    suggestions[uid] = {
                        'user_id': uid,
                        'username': u.username,
                        'nickname': getattr(u.profile, 'nickname', None) if hasattr(u, 'profile') else None,
                        'avatar_url': avatar_url,
                        'distance': float(best_distance),
                        'similarity': float(1 - best_distance)
                    }
        return Response({'suggestions': list(suggestions.values())})

    @action(detail=False, methods=['post'], url_path='verify-self')
    def verify_self(self, request):
        """
        用照片验证本人身份（仅与当前用户的人脸比对）
        POST /api/face/data/verify-self/
        Body:
        - face_image: 待验证的人脸图片
        - threshold: 容差阈值（默认0.6，越低越严格）
        """
        serializer = FaceVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not face_service.is_available():
            return Response(
                {'error': '人脸识别服务不可用'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        face_image_file = serializer.validated_data['face_image']
        threshold = serializer.validated_data['threshold']

        image = face_service.load_image_from_file(face_image_file)
        if image is None:
            return Response({'error': '无法加载图片'}, status=status.HTTP_400_BAD_REQUEST)

        # 提取上传图片编码
        encoding = face_service.get_face_encoding(image)
        if encoding is None:
            return Response({'error': '图片中未检测到人脸'}, status=status.HTTP_400_BAD_REQUEST)

        # 获取当前用户的主要人脸（或任意一条）
        my_face = FaceData.objects.filter(user=request.user, is_primary=True).first()
        if not my_face:
            my_face = FaceData.objects.filter(user=request.user).first()
        if not my_face:
            return Response({'error': '您尚未激活人脸识别'}, status=status.HTTP_404_NOT_FOUND)

        known_str = self._get_face_encoding_string(my_face)
        if not known_str:
            return Response({'error': '人脸编码缺失'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        known_encoding = face_service.string_to_encoding(known_str)
        distance = face_service.face_distance(known_encoding, encoding)
        similarity = 1 - float(distance)
        is_match = distance < float(threshold)

        if is_match:
            try:
                my_face.last_verified = timezone.now()
                my_face.save(update_fields=['last_verified'])
            except Exception:
                pass

        return Response({
            'matched': bool(is_match),
            'similarity': float(similarity),
            'distance': float(distance),
            'message': '身份验证通过' if is_match else '身份验证失败'
        })
    
    @action(detail=False, methods=['post'], url_path='compare')
    def compare_faces(self, request):
        """
        比较两张人脸图片
        POST /api/face/compare/
        
        Body:
        - image1: 第一张人脸图片
        - image2: 第二张人脸图片
        """
        serializer = FaceComparisonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # 检查人脸识别服务是否可用
        if not face_service.is_available():
            return Response(
                {'error': '人脸识别服务不可用'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        image1_file = serializer.validated_data['image1']
        image2_file = serializer.validated_data['image2']
        
        # 加载两张图片
        image1 = face_service.load_image_from_file(image1_file)
        image2 = face_service.load_image_from_file(image2_file)
        
        if image1 is None or image2 is None:
            return Response(
                {'error': '无法加载图片'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 提取两张图片的人脸特征
        encoding1 = face_service.get_face_encoding(image1)
        encoding2 = face_service.get_face_encoding(image2)
        
        if encoding1 is None:
            return Response(
                {'error': '第一张图片中未检测到人脸'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if encoding2 is None:
            return Response(
                {'error': '第二张图片中未检测到人脸'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 比较人脸
        is_match, distance = face_service.compare_faces(encoding1, encoding2)
        similarity = 1 - distance
        
        return Response({
            'is_match': is_match,
            'similarity': float(similarity),
            'distance': float(distance),
            'message': '两张图片是同一个人' if is_match else '两张图片不是同一个人'
        })
    
    @action(detail=True, methods=['post'], url_path='set-primary')
    def set_primary(self, request, pk=None):
        """
        将某个人脸设为主要人脸
        POST /api/face/{id}/set-primary/
        """
        face_data = self.get_object()
        
        # 检查权限：只能设置自己的人脸
        if face_data.user != request.user:
            return Response(
                {'error': '您只能设置自己的人脸'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # 将用户的其他人脸设为非主要
        FaceData.objects.filter(user=request.user, is_primary=True).update(is_primary=False)
        
        # 设置当前人脸为主要
        face_data.is_primary = True
        face_data.save()
        
        serializer = FaceDataSerializer(face_data)
        return Response({
            'message': '主要人脸设置成功',
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='my-faces')
    def my_faces(self, request):
        """
        获取当前用户的所有人脸数据
        GET /api/face/my-faces/
        """
        faces = FaceData.objects.filter(user=request.user).order_by('-is_primary', '-registered_at')
        serializer = FaceDataListSerializer(faces, many=True)
        
        return Response({
            'count': faces.count(),
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='stats')
    def statistics(self, request):
        """
        获取人脸识别统计信息
        GET /api/face/stats/
        """
        # 管理员才能查看统计信息
        if not hasattr(request.user, 'role') or request.user.role != 'admin':
            return Response(
                {'error': '权限不足'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        from django.db.models import Count
        from users.models import User
        
        total_users = User.objects.count()
        users_with_face = FaceData.objects.values('user').distinct().count()
        total_faces = FaceData.objects.count()
        primary_faces = FaceData.objects.filter(is_primary=True).count()
        
        return Response({
            'total_users': total_users,
            'users_with_face': users_with_face,
            'users_without_face': total_users - users_with_face,
            'total_faces': total_faces,
            'primary_faces': primary_faces,
            'backup_faces': total_faces - primary_faces,
            'average_faces_per_user': round(total_faces / users_with_face, 2) if users_with_face > 0 else 0
        })


class ContentStorageViewSet(viewsets.ReadOnlyModelViewSet):
    """内容存储 ViewSet（只读）"""
    
    queryset = ContentStorage.objects.all()
    serializer_class = ContentStorageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """管理员可以查看所有，普通用户看不到"""
        if hasattr(self.request.user, 'role') and self.request.user.role == 'admin':
            return ContentStorage.objects.all()
        return ContentStorage.objects.none()


class ProtectedFaceImageView(APIView):
    """
    受保护的人脸图片访问视图
    需要认证，且只能访问自己的或管理员可访问所有
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, face_id):
        """获取人脸图片"""
        # 获取人脸数据
        face_data = get_object_or_404(FaceData, id=face_id)
        
        # 权限检查：只能访问自己的人脸图片（管理员可以访问所有）
        is_admin = hasattr(request.user, 'role') and request.user.role == 'admin'
        if not is_admin and face_data.user != request.user:
            raise Http404("无权访问此图片")
        
        # 检查图片URL
        if not face_data.face_image_url:
            raise Http404("图片不存在")
        
        # 判断是文件路径还是storage ID
        if face_data.face_image_url.startswith('/media/'):
            # 从文件系统读取（受保护访问）
            file_path = face_data.face_image_url.replace('/media/', '')
            full_path = os.path.join(settings.MEDIA_ROOT, file_path)
            
            if not os.path.exists(full_path):
                raise Http404("图片文件不存在")
            
            return FileResponse(open(full_path, 'rb'), content_type='image/jpeg')
        else:
            # 从数据库读取
            try:
                storage_id = int(face_data.face_image_url)
                storage = ContentStorage.objects.get(
                    id=storage_id,
                    content_type='face_image'
                )
                
                if not storage.binary_content:
                    raise Http404("图片数据不存在")
                
                # 使用存储的 MIME 类型，如果没有则默认为 image/jpeg
                mime_type = storage.mime_type or 'image/jpeg'
                
                from django.http import HttpResponse
                return HttpResponse(storage.binary_content, content_type=mime_type)
            except (ValueError, ContentStorage.DoesNotExist):
                raise Http404("图片不存在")

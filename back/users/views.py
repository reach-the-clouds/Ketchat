from rest_framework import status, generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q, Count
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.http import JsonResponse
from users.tool import send_code as tool_send_code, verify_code as tool_verify_code
from users.tool.errors import format_serializer_error
from .models import User, UserProfile
from .serializers import (
    RegisterSerializer, LoginSerializer, UserSerializer, 
    UserProfileSerializer, ChangePasswordSerializer, UpdateContactSerializer
)


class RegisterView(generics.CreateAPIView):
    """用户注册视图"""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': format_serializer_error(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
        
        user = serializer.save()
        
        # 生成JWT token
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'message': '注册成功',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """用户登录视图"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'error': format_serializer_error(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
        
        user = serializer.validated_data['user']
        
        # 更新最后登录时间
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])
        
        # 生成JWT token
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'message': '登录成功',
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_200_OK)


class FaceLoginView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from users.tool.face_login import recognize_user_by_face
        from users.tool.errors import make_error, make_success
        face_image = request.FILES.get('face_image')
        threshold = float(request.data.get('threshold', 0.45))
        ok, data = recognize_user_by_face(face_image, threshold)
        if not ok:
            return Response(make_error(data.get('error')), status=data.get('status', status.HTTP_400_BAD_REQUEST))
        user = data['user']
        refresh = RefreshToken.for_user(user)
        return Response(make_success(
            f'人脸识别成功，欢迎回来 {user.username}！',
            user=UserSerializer(user).data,
            tokens={'refresh': str(refresh), 'access': str(refresh.access_token)},
            similarity=data['similarity']
        ), status=status.HTTP_200_OK)


class UserInfoView(generics.RetrieveAPIView):
    """获取当前用户信息"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user


class LogoutView(APIView):
    """用户登出视图"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return Response({'message': '登出成功'}, status=status.HTTP_200_OK)
        except Exception:
            return Response({'message': '登出失败'}, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """获取和更新用户档案"""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        # 获取或创建当前用户的档案
        profile, created = UserProfile.objects.get_or_create(
            user=self.request.user,
            defaults={'nickname': self.request.user.username}
        )
        return profile
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', True)  # 默认支持部分更新
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            from chat.models import ConversationParticipant
            layer = get_channel_layer()
            profile_data = serializer.data
            avatar_url = profile_data.get('avatar_url')
            nickname = profile_data.get('nickname')
            participant_ids = list(
                ConversationParticipant.objects.filter(
                    user_id=request.user.id,
                    is_deleted=False
                ).exclude(user_id=request.user.id).values_list('user_id', flat=True)
            )
            for pid in set(participant_ids):
                async_to_sync(layer.group_send)(
                    f'chat_user_{pid}',
                    {
                        'type': 'user_updated',
                        'user_id': request.user.id,
                        'avatar_url': avatar_url,
                        'nickname': nickname,
                    }
                )
        except Exception:
            pass
        
        return Response({
            'message': '个人资料更新成功',
            'profile': serializer.data
        }, status=status.HTTP_200_OK)
    
    def partial_update(self, request, *args, **kwargs):
        """支持PATCH方法"""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)


class ChangePasswordView(APIView):
    """修改密码"""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    
    def post(self, request):
        from face.utils import face_service
        from face.models import FaceData, ContentStorage
        face_image = request.FILES.get('face_image')
        threshold = float(request.data.get('threshold', 0.6))
        if not face_image:
            from face.models import FaceData
            my_face = FaceData.objects.filter(user=request.user, is_primary=True).first() or FaceData.objects.filter(user=request.user).first()
            if not my_face:
                return Response({'error': '您尚未激活人脸识别'}, status=status.HTTP_404_NOT_FOUND)
            if not my_face.last_verified or (timezone.now() - my_face.last_verified) > timedelta(seconds=120):
                return Response({'error': '请先进行实时人脸验证后再尝试修改密码'}, status=status.HTTP_403_FORBIDDEN)
            serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({'message': '密码修改成功，请重新登录'}, status=status.HTTP_200_OK)
        if not face_service.is_available():
            return Response({'error': '人脸识别服务不可用'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        image = face_service.load_image_from_file(face_image)
        if image is None:
            return Response({'error': '无法加载图片'}, status=status.HTTP_400_BAD_REQUEST)
        encoding = face_service.get_face_encoding(image)
        if encoding is None:
            return Response({'error': '图片中未检测到人脸'}, status=status.HTTP_400_BAD_REQUEST)
        my_face = FaceData.objects.filter(user=request.user, is_primary=True).first() or FaceData.objects.filter(user=request.user).first()
        if not my_face or not my_face.face_encoding:
            return Response({'error': '您尚未激活人脸识别'}, status=status.HTTP_404_NOT_FOUND)
        try:
            storage = ContentStorage.objects.get(id=int(my_face.face_encoding), content_type='face_encoding')
            known_str = storage.content
        except Exception:
            known_str = my_face.face_encoding
        if not known_str:
            return Response({'error': '人脸编码缺失'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        known_encoding = face_service.string_to_encoding(known_str)
        distance = face_service.face_distance(known_encoding, encoding)
        if not (distance < threshold):
            return Response({'error': '人脸验证失败'}, status=status.HTTP_403_FORBIDDEN)
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'message': '密码修改成功，请重新登录'
        }, status=status.HTTP_200_OK)


class UpdateContactView(APIView):
    """更新联系方式（邮箱和手机号）"""
    permission_classes = [permissions.IsAuthenticated]
    
    def put(self, request):
        serializer = UpdateContactSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            'message': '联系方式更新成功',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)


class SearchUsersView(APIView):
    """搜索用户（通过用户名、昵称、邮箱）"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        
        if not query:
            return Response({
                'error': '请提供搜索关键词'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 搜索用户名、昵称、邮箱
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(profile__nickname__icontains=query),
            is_active=True,
            role='user'
        ).exclude(
            id=request.user.id  # 排除自己
        ).select_related('profile').distinct()[:20]  # 最多返回20个结果
        
        # 序列化结果，包含用户基本信息和档案
        results = []
        for user in users:
            user_data = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
            }
            
            # 添加档案信息
            if hasattr(user, 'profile'):
                # 生成头像URL
                avatar_url = None
                if user.profile.avatar_storage_id:
                    v = int(user.profile.updated_at.timestamp()) if user.profile.updated_at else int(user.profile.created_at.timestamp())
                    avatar_url = f"/api/users/avatar/{user.profile.avatar_storage_id}/?v={v}"
                
                user_data.update({
                    'nickname': user.profile.nickname,
                    'avatar_url': avatar_url,
                    'bio': user.profile.bio,
                })
            
            results.append(user_data)
        
        return Response(results, status=status.HTTP_200_OK)


class RecommendUsersView(APIView):
    """推荐用户（基于共同好友数量）"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        from social.models import Friendship
        
        # 获取当前用户的好友ID列表
        my_friend_ids = Friendship.objects.filter(
            Q(user=request.user, status='accepted') | 
            Q(friend=request.user, status='accepted')
        ).values_list('friend_id', 'user_id')
        
        # 扁平化好友ID列表
        friends = set()
        for user_id, friend_id in my_friend_ids:
            friends.add(user_id)
            friends.add(friend_id)
        friends.discard(request.user.id)
        
        # 获取好友的好友（排除已经是好友的和自己）
        potential_friends = Friendship.objects.filter(
            Q(user_id__in=friends, status='accepted') | 
            Q(friend_id__in=friends, status='accepted')
        ).exclude(
            Q(user=request.user) | Q(friend=request.user)
        ).values_list('user_id', 'friend_id')
        
        # 统计共同好友数量
        mutual_friends_count = {}
        for user_id, friend_id in potential_friends:
            for uid in [user_id, friend_id]:
                if uid != request.user.id and uid not in friends:
                    mutual_friends_count[uid] = mutual_friends_count.get(uid, 0) + 1
        
        # 按共同好友数量排序，取前10个
        recommended_ids = sorted(
            mutual_friends_count.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:10]
        
        # 如果推荐用户不足，补充最近注册的用户
        if len(recommended_ids) < 10:
            recent_users = User.objects.filter(
                is_active=True,
                role='user'
            ).exclude(
                Q(id=request.user.id) | 
                Q(id__in=friends) |
                Q(id__in=[uid for uid, _ in recommended_ids])
            ).order_by('-date_joined')[:10 - len(recommended_ids)]
            
            for user in recent_users:
                recommended_ids.append((user.id, 0))
        
        # 获取推荐用户的详细信息
        recommended_user_ids = [uid for uid, _ in recommended_ids]
        users = User.objects.filter(
            id__in=recommended_user_ids,
            is_active=True,
            role='user'
        ).select_related('profile')
        
        # 构建结果
        results = []
        mutual_counts = {uid: count for uid, count in recommended_ids}
        
        for user in users:
            user_data = {
                'id': user.id,
                'username': user.username,
                'mutualFriends': mutual_counts.get(user.id, 0),
            }
            
            if hasattr(user, 'profile'):
                # 生成头像URL
                avatar_url = None
                if user.profile.avatar_storage_id:
                    v = int(user.profile.updated_at.timestamp()) if user.profile.updated_at else int(user.profile.created_at.timestamp())
                    avatar_url = f"/api/users/avatar/{user.profile.avatar_storage_id}/?v={v}"
                
                user_data.update({
                    'nickname': user.profile.nickname,
                    'avatar_url': avatar_url,
                    'bio': user.profile.bio,
                })
            
            results.append(user_data)
        
        # 按共同好友数量排序
        results.sort(key=lambda x: x['mutualFriends'], reverse=True)
        
        return Response(results, status=status.HTTP_200_OK)


class UploadAvatarView(APIView):
    """上传头像API - 直接存储到数据库"""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """上传头像"""
        from face.models import ContentStorage
        
        if 'avatar' not in request.FILES:
            return Response({
                'error': '请选择要上传的头像'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        avatar = request.FILES['avatar']
        
        # 验证文件类型
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
        if avatar.content_type not in allowed_types:
            return Response({
                'error': '不支持的图片格式，仅支持 JPG, PNG, GIF, WEBP'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证文件大小（最大5MB）
        max_size = 5 * 1024 * 1024  # 5MB
        if avatar.size > max_size:
            return Response({
                'error': '头像大小不能超过5MB'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # 获取或创建用户资料
            profile, created = UserProfile.objects.get_or_create(
                user=request.user,
                defaults={'nickname': request.user.username}
            )
            
            # 读取头像二进制数据
            avatar_binary = avatar.read()
            
            # 如果用户已有头像，更新；否则创建新的
            if profile.avatar_storage_id:
                # 更新现有头像
                storage = ContentStorage.objects.filter(id=profile.avatar_storage_id).first()
                if storage:
                    storage.binary_content = avatar_binary
                    storage.content = avatar.content_type  # 存储MIME类型
                    storage.save()
                    storage_id = storage.id
                else:
                    # 如果引用的存储不存在，创建新的
                    storage = ContentStorage.objects.create(
                        content_type='avatar',
                        reference_table='user_profile',
                        reference_id=profile.id,
                        content=avatar.content_type,  # 存储MIME类型
                        binary_content=avatar_binary
                    )
                    storage_id = storage.id
                    profile.avatar_storage_id = storage_id
                    profile.save()
            else:
                # 创建新头像存储
                storage = ContentStorage.objects.create(
                    content_type='avatar',
                    reference_table='user_profile',
                    reference_id=profile.id,
                    content=avatar.content_type,  # 存储MIME类型
                    binary_content=avatar_binary
                )
                storage_id = storage.id
                profile.avatar_storage_id = storage_id
                profile.save()
            
            profile.updated_at = timezone.now()
            profile.save()
            v = int(profile.updated_at.timestamp())
            avatar_url = f"/api/users/avatar/{storage_id}/?v={v}"
            try:
                from channels.layers import get_channel_layer
                from asgiref.sync import async_to_sync
                from chat.models import ConversationParticipant
                layer = get_channel_layer()
                participant_ids = list(
                    ConversationParticipant.objects.filter(
                        user_id=request.user.id,
                        is_deleted=False
                    ).exclude(user_id=request.user.id).values_list('user_id', flat=True)
                )
                for pid in set(participant_ids):
                    async_to_sync(layer.group_send)(
                        f'chat_user_{pid}',
                        {
                            'type': 'user_updated',
                            'user_id': request.user.id,
                            'avatar_url': avatar_url,
                            'nickname': profile.nickname,
                        }
                    )
            except Exception:
                pass
            
            return Response({
                'avatar_url': avatar_url,
                'avatar_storage_id': storage_id,
                'message': '头像上传成功'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'error': f'上传失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetAvatarView(APIView):
    """获取头像图片 - 从数据库读取"""
    permission_classes = [permissions.AllowAny]  # 允许任何人访问头像
    
    def get(self, request, storage_id):
        """根据storage_id获取头像图片"""
        from face.models import ContentStorage
        from django.http import HttpResponse
        
        try:
            storage = ContentStorage.objects.get(id=storage_id, content_type='avatar')
            
            if not storage.binary_content:
                return Response({
                    'error': '头像数据不存在'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # 获取MIME类型，默认为image/jpeg
            mime_type = storage.content if storage.content else 'image/jpeg'
            
            # 返回二进制图片数据
            response = HttpResponse(storage.binary_content, content_type=mime_type)
            response['Cache-Control'] = 'public, max-age=0, must-revalidate'
            return response
            
        except ContentStorage.DoesNotExist:
            return Response({
                'error': '头像不存在'
            }, status=status.HTTP_404_NOT_FOUND)


class UserProfileByIdView(APIView):
    """获取指定用户的资料"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, user_id):
        """获取指定用户的资料"""
        try:
            user = User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist:
            return Response({
                'error': '用户不存在'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # 获取或创建用户资料
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={'nickname': user.username}
        )
        
        # 生成头像URL
        avatar_url = None
        if profile.avatar_storage_id:
            v = int(profile.updated_at.timestamp()) if profile.updated_at else int(profile.created_at.timestamp())
            avatar_url = f"/api/users/avatar/{profile.avatar_storage_id}/?v={v}"
        
        # 构建返回数据
        data = {
            'id': user.id,
            'username': user.username,
            'email': user.email if user == request.user else None,  # 只有自己才能看到邮箱
            'nickname': profile.nickname,
            'avatar_url': avatar_url,
            'bio': profile.bio,
            'gender': profile.gender,
            'birthday': profile.birthday,
            'location': profile.location,
            'created_at': profile.created_at,
            'updated_at': profile.updated_at,
        }
        
        return Response(data, status=status.HTTP_200_OK)


class DeleteAccountView(APIView):
    """注销账户视图"""
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    
    def post(self, request):
        """注销当前用户账户"""
        user = request.user
        
        # 验证密码（安全确认）
        password = request.data.get('password')
        if not password:
            return Response({
                'error': '请提供密码以确认注销操作'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证密码是否正确
        if not user.check_password(password):
            return Response({
                'error': '密码错误，无法注销账户'
            }, status=status.HTTP_400_BAD_REQUEST)
        from face.models import FaceData
        from users.tool import is_verified
        email_ok = False
        try:
            email_ok = bool(user.email) and is_verified(email=user.email)
        except Exception:
            email_ok = False
        face_ok = False
        my_face = FaceData.objects.filter(user=request.user, is_primary=True).first() or FaceData.objects.filter(user=request.user).first()
        from django.conf import settings
        _grace = getattr(settings, 'FACE_VERIFY_GRACE_SECONDS', 10)
        if my_face and my_face.last_verified and (timezone.now() - my_face.last_verified) <= timedelta(seconds=_grace):
            face_ok = True
        if not (email_ok or face_ok):
            if not my_face:
                return Response({'error': '请完成邮箱验证码或激活并进行人脸验证'}, status=status.HTTP_403_FORBIDDEN)
            return Response({'error': f'请完成邮箱验证码或在{_grace}秒内进行人脸验证'}, status=status.HTTP_403_FORBIDDEN)
        try:
            user.delete()
            return Response({'message': '账户已成功注销'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': f'注销账户失败: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PrivacySettingsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        from face.models import ContentStorage
        profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={'nickname': request.user.username})
        storage = ContentStorage.objects.filter(content_type='privacy_settings', reference_table='user_profile', reference_id=profile.id).first()
        defaults = {'allow_face_tag': True, 'require_face_for_friend_requests': False}
        if not storage or not storage.content:
            return Response(defaults, status=status.HTTP_200_OK)
        try:
            import json
            data = json.loads(storage.content)
            result = {
                'allow_face_tag': bool(data.get('allow_face_tag', True)),
                'require_face_for_friend_requests': bool(data.get('require_face_for_friend_requests', False))
            }
            return Response(result, status=status.HTTP_200_OK)
        except Exception:
            return Response(defaults, status=status.HTTP_200_OK)
    def put(self, request):
        from face.models import ContentStorage
        profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={'nickname': request.user.username})
        try:
            allow_face_tag = bool(request.data.get('allow_face_tag', True))
            require_face = bool(request.data.get('require_face_for_friend_requests', False))
        except Exception:
            allow_face_tag = True
            require_face = False
        import json
        content = json.dumps({'allow_face_tag': allow_face_tag, 'require_face_for_friend_requests': require_face})
        storage, _ = ContentStorage.objects.update_or_create(
            content_type='privacy_settings',
            reference_table='user_profile',
            reference_id=profile.id,
            defaults={'content': content}
        )
        return Response({'message': '隐私设置已更新', 'settings': {'allow_face_tag': allow_face_tag, 'require_face_for_friend_requests': require_face}}, status=status.HTTP_200_OK)


class SendVerificationCodeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        phone = request.data.get('phone')
        if not email and not phone:
            return Response({'error': '请提供邮箱或手机号'}, status=status.HTTP_400_BAD_REQUEST)
        resp = tool_send_code(email=email, phone=phone)
        return Response(resp, status=status.HTTP_200_OK)


class VerifyCodeView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = request.data.get('email')
        phone = request.data.get('phone')
        code = request.data.get('code')
        if not email and not phone:
            return Response({'error': '请提供邮箱或手机号'}, status=status.HTTP_400_BAD_REQUEST)
        ok, err = tool_verify_code(email=email, phone=phone, code=code)
        if not ok:
            return Response({'error': err or '验证码错误'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': '验证成功'}, status=status.HTTP_200_OK)

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.core.files.storage import default_storage
from django.conf import settings
import os
import uuid

from .models import Post, Comment, Like, Friendship
from .serializers import (
    PostSerializer, PostCreateSerializer, CommentSerializer,
    LikeSerializer, FriendshipSerializer, FriendRequestSerializer
)
from users.models import User


class PostViewSet(viewsets.ModelViewSet):
    """动态管理ViewSet"""
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PostCreateSerializer
        return PostSerializer
    
    def get_queryset(self):
        """获取动态列表 - 根据可见性过滤"""
        user = self.request.user
        
        # 支持通过user_id参数过滤指定用户的动态
        user_id = self.request.query_params.get('user_id')
        
        if user_id:
            # 查询指定用户的动态
            try:
                target_user = User.objects.get(id=user_id, is_active=True)
            except User.DoesNotExist:
                return Post.objects.none()
            
            # 检查是否是好友
            is_friend = Friendship.objects.filter(
                Q(user=user, friend=target_user, status='accepted') |
                Q(user=target_user, friend=user, status='accepted')
            ).exists()
            
            # 根据关系返回相应的动态
            if target_user == user:
                # 自己的所有动态
                return Post.objects.filter(user=target_user).select_related('user', 'user__profile')
            elif is_friend:
                # 好友的公开和好友可见动态
                return Post.objects.filter(
                    user=target_user,
                    visibility__in=['public', 'friends']
                ).select_related('user', 'user__profile')
            else:
                # 非好友只能看到公开动态
                return Post.objects.filter(
                    user=target_user,
                    visibility='public'
                ).select_related('user', 'user__profile')
        
        # 默认返回所有可见动态
        # 获取用户的好友ID列表
        friend_ids = Friendship.objects.filter(
            Q(user=user, status='accepted') | Q(friend=user, status='accepted')
        ).values_list('friend_id', 'user_id')
        
        # 扁平化好友ID列表
        friends = set()
        for user_id, friend_id in friend_ids:
            friends.add(user_id)
            friends.add(friend_id)
        friends.discard(user.id)
        
        # 构建查询条件
        return Post.objects.filter(
            Q(visibility='public') |  # 公开动态
            Q(visibility='friends', user_id__in=friends) |  # 好友的好友可见动态
            Q(user=user)  # 自己的所有动态
        ).select_related('user', 'user__profile').distinct()
    
    def perform_create(self, serializer):
        """创建动态时自动设置用户"""
        serializer.save(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """创建动态并返回完整数据"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save(user=request.user)
        
        # 使用PostSerializer返回完整的动态数据（包含用户信息）
        output_serializer = PostSerializer(post, context={'request': request})
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        """点赞动态"""
        post = self.get_object()
        like, created = Like.objects.get_or_create(post=post, user=request.user)
        
        if created:
            # 更新点赞计数
            post.likes_count += 1
            post.save(update_fields=['likes_count'])
            return Response({'message': '点赞成功'}, status=status.HTTP_201_CREATED)
        else:
            return Response({'message': '您已经点赞过了'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def unlike(self, request, pk=None):
        """取消点赞"""
        post = self.get_object()
        deleted, _ = Like.objects.filter(post=post, user=request.user).delete()
        
        if deleted:
            # 更新点赞计数
            post.likes_count = max(0, post.likes_count - 1)
            post.save(update_fields=['likes_count'])
            return Response({'message': '取消点赞成功'})
        else:
            return Response({'message': '您还未点赞'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'])
    def comments(self, request, pk=None):
        """获取动态的所有评论"""
        post = self.get_object()
        comments = Comment.objects.filter(post=post, parent__isnull=True).select_related('user', 'user__profile')
        serializer = CommentSerializer(comments, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def comment(self, request, pk=None):
        """评论动态"""
        post = self.get_object()
        serializer = CommentSerializer(data=request.data)
        
        if serializer.is_valid():
            serializer.save(user=request.user, post=post)
            # 更新评论计数
            post.comments_count += 1
            post.save(update_fields=['comments_count'])
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def my_posts(self, request):
        """获取我的动态"""
        posts = Post.objects.filter(user=request.user).select_related('user', 'user__profile').order_by('-created_at')
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def timeline(self, request):
        """获取时间线（好友动态）"""
        # 获取好友ID列表
        friend_ids = Friendship.objects.filter(
            Q(user=request.user, status='accepted') | Q(friend=request.user, status='accepted')
        ).values_list('friend_id', 'user_id')
        
        friends = set()
        for user_id, friend_id in friend_ids:
            friends.add(user_id)
            friends.add(friend_id)
        friends.discard(request.user.id)
        
        # 获取好友的公开和好友可见动态
        posts = Post.objects.filter(
            user_id__in=friends,
            visibility__in=['public', 'friends']
        ).select_related('user', 'user__profile').order_by('-created_at')
        
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)


class CommentViewSet(viewsets.ModelViewSet):
    """评论管理ViewSet"""
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """获取评论列表"""
        return Comment.objects.select_related('user', 'user__profile', 'post')
    
    def perform_create(self, serializer):
        """创建评论时自动设置用户"""
        comment = serializer.save(user=self.request.user)
        # 更新动态的评论计数
        post = comment.post
        post.comments_count += 1
        post.save(update_fields=['comments_count'])
    
    def perform_destroy(self, instance):
        """删除评论时更新计数"""
        post = instance.post
        instance.delete()
        post.comments_count = max(0, post.comments_count - 1)
        post.save(update_fields=['comments_count'])
    
    @action(detail=True, methods=['get'])
    def replies(self, request, pk=None):
        """获取评论的所有回复"""
        comment = self.get_object()
        replies = comment.replies.select_related('user', 'user__profile')
        serializer = self.get_serializer(replies, many=True)
        return Response(serializer.data)


class FriendshipViewSet(viewsets.ModelViewSet):
    """好友关系管理ViewSet"""
    serializer_class = FriendshipSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def get_queryset(self):
        """获取好友关系列表"""
        user = self.request.user
        return Friendship.objects.filter(
            Q(user=user) | Q(friend=user)
        ).select_related('user', 'user__profile', 'friend', 'friend__profile')
    
    @action(detail=False, methods=['post'])
    def send_request(self, request):
        """发送好友请求"""
        serializer = FriendRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        friend_id = serializer.validated_data['friend_id']
        
        # 检查是否是自己
        if friend_id == request.user.id:
            return Response({'error': '不能添加自己为好友'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查好友是否存在
        friend = get_object_or_404(User, id=friend_id)
        if friend.is_staff or friend.is_superuser:
            return Response({'error': '不能向管理员发送好友请求'}, status=status.HTTP_403_FORBIDDEN)

        require_face = False
        try:
            from users.models import UserProfile
            from face.models import ContentStorage
            import json
            profile = UserProfile.objects.filter(user=friend).first()
            if profile:
                storage = ContentStorage.objects.filter(content_type='privacy_settings', reference_table='user_profile', reference_id=profile.id).first()
                if storage and storage.content:
                    data = json.loads(storage.content)
                    require_face = bool(data.get('require_face_for_friend_requests', False))
        except Exception:
            require_face = False

        if require_face:
            from face.utils import face_service
            from face.models import FaceData, ContentStorage as CS
            face_image = request.FILES.get('face_image')
            threshold = float(request.data.get('threshold', 0.6))
            if not face_image:
                return Response({'error': '需要本人人脸验证，请上传面部照片'}, status=status.HTTP_400_BAD_REQUEST)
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
                storage = CS.objects.get(id=int(my_face.face_encoding), content_type='face_encoding')
                known_str = storage.content
            except Exception:
                known_str = my_face.face_encoding
            if not known_str:
                return Response({'error': '人脸编码缺失'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            known_encoding = face_service.string_to_encoding(known_str)
            distance = face_service.face_distance(known_encoding, encoding)
            if not (distance < threshold):
                return Response({'error': '人脸验证失败'}, status=status.HTTP_403_FORBIDDEN)
        
        # 检查是否已经是好友
        existing = Friendship.objects.filter(
            Q(user=request.user, friend=friend) | Q(user=friend, friend=request.user)
        ).first()
        
        if existing:
            if existing.status == 'accepted':
                return Response({'error': '您已经是好友了'}, status=status.HTTP_400_BAD_REQUEST)
            elif existing.status == 'pending':
                return Response({'error': '已有待处理的好友请求'}, status=status.HTTP_400_BAD_REQUEST)
            elif existing.status == 'blocked':
                return Response({'error': '无法添加该用户为好友'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建好友请求
        friendship = Friendship.objects.create(
            user=request.user,
            friend=friend,
            status='pending'
        )
        
        serializer = FriendshipSerializer(friendship)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """接受好友请求"""
        friendship = self.get_object()
        
        # 只有被请求的用户才能接受
        if friendship.friend != request.user:
            return Response({'error': '您无权接受此请求'}, status=status.HTTP_403_FORBIDDEN)
        
        if friendship.status != 'pending':
            return Response({'error': '该请求已处理'}, status=status.HTTP_400_BAD_REQUEST)
        
        require_face = False
        try:
            from users.models import UserProfile
            from face.models import ContentStorage
            import json
            profile = UserProfile.objects.filter(user=request.user).first()
            if profile:
                storage = ContentStorage.objects.filter(content_type='privacy_settings', reference_table='user_profile', reference_id=profile.id).first()
                if storage and storage.content:
                    data = json.loads(storage.content)
                    require_face = bool(data.get('require_face_for_friend_requests', False))
        except Exception:
            require_face = False

        if require_face:
            from face.utils import face_service
            from face.models import FaceData, ContentStorage as CS
            face_image = request.FILES.get('face_image')
            threshold = float(request.data.get('threshold', 0.6))
            if not face_image:
                return Response({'error': '需要本人人脸验证，请上传面部照片'}, status=status.HTTP_400_BAD_REQUEST)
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
                storage = CS.objects.get(id=int(my_face.face_encoding), content_type='face_encoding')
                known_str = storage.content
            except Exception:
                known_str = my_face.face_encoding
            if not known_str:
                return Response({'error': '人脸编码缺失'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            known_encoding = face_service.string_to_encoding(known_str)
            distance = face_service.face_distance(known_encoding, encoding)
            if not (distance < threshold):
                return Response({'error': '人脸验证失败'}, status=status.HTTP_403_FORBIDDEN)

        friendship.status = 'accepted'
        friendship.save()
        
        serializer = self.get_serializer(friendship)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """拒绝好友请求"""
        friendship = self.get_object()
        
        # 只有被请求的用户才能拒绝
        if friendship.friend != request.user:
            return Response({'error': '您无权拒绝此请求'}, status=status.HTTP_403_FORBIDDEN)
        
        if friendship.status != 'pending':
            return Response({'error': '该请求已处理'}, status=status.HTTP_400_BAD_REQUEST)
        
        friendship.delete()
        return Response({'message': '已拒绝好友请求'})
    
    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        """拉黑用户"""
        friendship = self.get_object()
        
        # 只有请求发起者可以拉黑
        if friendship.user != request.user:
            return Response({'error': '您无权执行此操作'}, status=status.HTTP_403_FORBIDDEN)
        
        friendship.status = 'blocked'
        friendship.save()
        
        serializer = self.get_serializer(friendship)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def unfriend(self, request, pk=None):
        """解除好友关系或取消待处理请求（双方均可执行）"""
        friendship = self.get_object()
        if not (friendship.user == request.user or friendship.friend == request.user):
            return Response({'error': '您无权执行此操作'}, status=status.HTTP_403_FORBIDDEN)
        friendship.delete()
        return Response({'message': '已删除好友关系'}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def friends_list(self, request):
        """获取好友列表"""
        user = request.user
        friendships = Friendship.objects.filter(
            Q(user=user, status='accepted') | Q(friend=user, status='accepted')
        ).select_related('user', 'user__profile', 'friend', 'friend__profile')
        
        serializer = self.get_serializer(friendships, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending_requests(self, request):
        """获取待处理的好友请求"""
        pending = Friendship.objects.filter(
            friend=request.user,
            status='pending'
        ).select_related('user', 'user__profile')
        
        serializer = self.get_serializer(pending, many=True)
        return Response(serializer.data)


from rest_framework.views import APIView


class ImageUploadView(APIView):
    """图片上传API"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """上传图片"""
        from .models import MediaMetadata
        
        if 'image' not in request.FILES:
            return Response({
                'error': '请选择要上传的图片'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        image = request.FILES['image']
        
        # 验证文件类型
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
        if image.content_type not in allowed_types:
            return Response({
                'error': '不支持的图片格式，仅支持 JPG, PNG, GIF, WEBP'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证文件大小（最大5MB）
        max_size = 5 * 1024 * 1024  # 5MB
        if image.size > max_size:
            return Response({
                'error': '图片大小不能超过5MB'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # 生成唯一文件名
            ext = image.name.split('.')[-1]
            filename = f"{uuid.uuid4()}.{ext}"
            
            # 保存文件
            file_path = os.path.join('posts', filename)
            saved_path = default_storage.save(file_path, image)
            
            # 生成文件访问URL
            file_url = f'{settings.MEDIA_URL}{saved_path}'
            
            # 创建MediaMetadata记录
            media = MediaMetadata.objects.create(
                file_url=file_url,
                file_type='image',
                mime_type=image.content_type,
                file_size=image.size
            )
            
            return Response({
                'media_metadata_id': media.id,
                'url': request.build_absolute_uri(file_url),
                'filename': filename
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'error': f'上传失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UserStatsView(APIView):
    """用户社交统计数据API"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """获取用户的社交统计数据"""
        # 支持通过user_id参数查询指定用户，默认查询当前用户
        user_id = request.query_params.get('user_id')
        
        if user_id:
            try:
                user = User.objects.get(id=user_id, is_active=True)
            except User.DoesNotExist:
                return Response({
                    'error': '用户不存在'
                }, status=status.HTTP_404_NOT_FOUND)
        else:
            user = request.user
        
        # 统计发布的动态数量
        posts_count = Post.objects.filter(user=user).count()
        
        # 统计好友数量
        friends_count = Friendship.objects.filter(
            Q(user=user, status='accepted') | Q(friend=user, status='accepted')
        ).count()
        
        # 统计获得的点赞数量（用户发布的所有动态获得的总点赞数）
        user_posts = Post.objects.filter(user=user).values_list('id', flat=True)
        likes_count = Like.objects.filter(post_id__in=user_posts).count()
        
        # 返回统计数据
        return Response({
            'posts': posts_count,
            'friends': friends_count,
            'likes': likes_count
        }, status=status.HTTP_200_OK)

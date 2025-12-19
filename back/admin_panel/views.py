# 导入必要的Django REST框架组件
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

# 导入Django核心组件
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta

# 导入应用模型
from users.models import User, UserProfile
from social.models import Post, Comment, Like, Friendship
from news.models import News
from chat.models import Message, Conversation

# 导入管理员权限和序列化器
from .permissions import IsAdminUser
from .serializers import (
    AdminUserListSerializer,
    AdminUserDetailSerializer,
    AdminUserUpdateSerializer,
    AdminNewsSerializer,
    AdminPostSerializer,
    AdminCommentSerializer,
    AdminStatsSerializer,
)


# 自定义分页类，用于控制分页行为
class StandardResultsSetPagination(PageNumberPagination):
    """
    标准分页配置，用于控制分页行为，确保API响应中数据的分页展示。
    - page_size: 默认每页显示20条记录。
    - page_size_query_param: 允许客户端通过此参数自定义每页显示数量。
    - max_page_size: 每页最多显示100条记录，防止客户端请求过多数据。
    """
    page_size = 20  # 默认每页显示的记录数
    page_size_query_param = 'page_size'  # 用于指定每页大小的查询参数名
    max_page_size = 100


# ==================== 用户管理视图 ====================
class AdminUserViewSet(viewsets.ModelViewSet):
    """
    管理员用户管理视图集，提供用户相关的管理功能。
    功能包括：
    - list: 获取用户列表（支持搜索、筛选）。
    - retrieve: 获取用户详情。
    - update/partial_update: 更新用户信息。
    - toggle_active: 启用/禁用用户。
    - stats: 用户统计信息。
    """
    # 设置权限类，只有管理员用户才能访问这些视图
    permission_classes = [IsAdminUser]
    # 使用标准分页类
    pagination_class = StandardResultsSetPagination
    # 配置过滤后端，支持搜索和排序
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    # 配置可搜索的字段
    search_fields = ['username', 'email', 'phone', 'profile__nickname']
    # 配置可排序的字段
    ordering_fields = ['date_joined', 'last_login', 'id']
    # 默认按注册时间倒序排列（最新注册的用户在前）
    ordering = ['-date_joined']

    def get_queryset(self):
        """
        获取用户查询集，支持筛选和统计信息。
        返回带有以下统计信息的用户查询集：
        - posts_count: 用户发布的帖子数量。
        - friends_count: 用户的好友数量（仅已接受的好友关系）。
        """
        # 使用select_related优化profile关联查询
        # 使用annotate添加统计字段
        queryset = User.objects.select_related('profile').annotate(
            posts_count=Count('posts', distinct=True),
            friends_count=Count('friendships', distinct=True, filter=Q(friendships__status='accepted'))
        )

        # 角色筛选 - 根据用户角色过滤查询集
        role = self.request.query_params.get('role')
        if role:
            queryset = queryset.filter(role=role)

        # 状态筛选 - 根据用户激活状态过滤查询集
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            # 将字符串'true'/'false'转换为布尔值
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        return queryset

    def get_serializer_class(self):
        """
        根据不同的操作返回相应的序列化器。
        返回：
        - retrieve: AdminUserDetailSerializer - 用于获取用户详情。
        - update/partial_update: AdminUserUpdateSerializer - 用于更新用户信息。
        - 其他操作: AdminUserListSerializer - 用于获取用户列表。
        """
        if self.action == 'retrieve':
            return AdminUserDetailSerializer
        elif self.action in ['update', 'partial_update']:
            return AdminUserUpdateSerializer
        return AdminUserListSerializer

    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """切换用户启用/禁用状态"""
        user = self.get_object()

        # 不能禁用自己
        if user.id == request.user.id:
            return Response(
                {'error': '不能禁用自己的账号'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.is_active = not user.is_active
        user.save()

        return Response({
            'status': 'success',
            'is_active': user.is_active,
            'message': f'用户已{"启用" if user.is_active else "禁用"}'
        })

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """用户统计信息"""
        total = User.objects.count()
        active = User.objects.filter(is_active=True).count()
        admins = User.objects.filter(role='admin').count()
        today = timezone.now().date()
        new_today = User.objects.filter(date_joined__date=today).count()

        return Response({
            'total_users': total,
            'active_users': active,
            'inactive_users': total - active,
            'admin_users': admins,
            'regular_users': total - admins,
            'new_users_today': new_today,
        })


# ==================== 新闻管理视图 ====================
class AdminNewsViewSet(viewsets.ModelViewSet):
    """
    管理员新闻管理视图集，提供新闻相关的管理功能。
    功能包括：
    - list: 获取新闻列表。
    - retrieve: 获取新闻详情。
    - create: 创建新闻。
    - update/partial_update: 更新新闻。
    - destroy: 删除新闻。
    - batch_delete: 批量删除。
    """
    queryset = News.objects.all().order_by('-created_at')
    serializer_class = AdminNewsSerializer
    permission_classes = [IsAdminUser]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'content', 'author']
    ordering_fields = ['created_at', 'views_count']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = super().get_queryset()

        # 分类筛选
        category = self.request.query_params.get('category')
        if category:
            mapping = {
                '科技': 'tech',
                '科学': 'science',
                '人工智能': 'ai',
                '其他': 'other'
            }
            code = mapping.get(category, category)
            queryset = queryset.filter(category=code)

        # 是否过期筛选
        is_expired = self.request.query_params.get('is_expired')
        if is_expired is not None:
            if is_expired.lower() == 'true':
                queryset = queryset.filter(
                    created_at__lt=timezone.now() - timedelta(days=1)
                )
            else:
                queryset = queryset.filter(
                    created_at__gte=timezone.now() - timedelta(days=1)
                )

        return queryset

    def destroy(self, request, *args, **kwargs):
        """删除单条新闻"""
        obj = self.get_object()
        pk = obj.pk
        obj.delete()
        return Response({'status': 'success', 'deleted_id': pk}, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def batch_delete(self, request):
        """批量删除新闻"""
        ids = request.data.get('ids', [])
        if not ids:
            return Response(
                {'error': '请提供要删除的新闻ID列表'},
                status=status.HTTP_400_BAD_REQUEST
            )

        deleted_count = News.objects.filter(id__in=ids).delete()[0]

        return Response({
            'status': 'success',
            'deleted_count': deleted_count,
            'message': f'成功删除 {deleted_count} 条新闻'
        })

    @action(detail=False, methods=['delete'])
    def clear_expired(self, request):
        """清除过期新闻"""
        expire_time = timezone.now() - timedelta(days=1)
        deleted_count = News.objects.filter(created_at__lt=expire_time).delete()[0]

        return Response({
            'status': 'success',
            'deleted_count': deleted_count,
            'message': f'成功清除 {deleted_count} 条过期新闻'
        })


# ==================== 帖子管理视图 ====================
class AdminPostViewSet(viewsets.ModelViewSet):
    """
    管理员帖子管理视图集，提供帖子相关的管理功能。
    功能包括：
    - list: 获取帖子列表。
    - retrieve: 获取帖子详情。
    - destroy: 删除帖子。
    - batch_delete: 批量删除。
    """
    queryset = Post.objects.select_related('user', 'user__profile').all()
    serializer_class = AdminPostSerializer
    permission_classes = [IsAdminUser]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['content', 'user__username']
    ordering_fields = ['created_at', 'likes_count', 'comments_count']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = super().get_queryset()

        # 用户筛选
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        # 可见性筛选
        visibility = self.request.query_params.get('visibility')
        if visibility:
            queryset = queryset.filter(visibility=visibility)

        return queryset

    @action(detail=False, methods=['post'])
    def batch_delete(self, request):
        """批量删除帖子"""
        ids = request.data.get('ids', [])
        if not ids:
            return Response(
                {'error': '请提供要删除的帖子ID列表'},
                status=status.HTTP_400_BAD_REQUEST
            )

        deleted_count = Post.objects.filter(id__in=ids).delete()[0]

        return Response({
            'status': 'success',
            'deleted_count': deleted_count,
            'message': f'成功删除 {deleted_count} 条帖子'
        })


class AdminCommentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    管理员评论管理视图集，提供评论相关的管理功能。
    功能包括：
    - list: 获取评论列表。
    - retrieve: 获取评论详情。
    - destroy: 删除评论。
    """
    queryset = Comment.objects.select_related('user', 'user__profile', 'post').all()
    serializer_class = AdminCommentSerializer
    permission_classes = [IsAdminUser]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['content', 'user__username']
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    def get_queryset(self):
        queryset = super().get_queryset()
        # 帖子筛选
        post_id = self.request.query_params.get('post_id')
        if post_id:
            queryset = queryset.filter(post_id=post_id)

        # 用户筛选
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        return queryset

    def destroy(self, request, *args, **kwargs):
        """删除评论"""
        comment = self.get_object()
        comment.delete()
        return Response({'status': 'success', 'message': '评论已删除'})


# ==================== 统计数据视图 ====================
class AdminStatsViewSet(viewsets.ViewSet):
    """
    管理员统计数据视图集，提供系统相关的统计信息。
    功能包括：
    - overview: 系统概览统计。
    - user_trends: 用户增长趋势。
    - content_stats: 内容统计。
    """
    permission_classes = [IsAdminUser]

    @action(detail=False, methods=['get'])
    def overview(self, request):
        """系统概览统计"""
        today = timezone.now().date()

        # 用户统计
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        new_users_today = User.objects.filter(date_joined__date=today).count()

        # 内容统计
        total_posts = Post.objects.count()
        new_posts_today = Post.objects.filter(created_at__date=today).count()
        total_comments = Comment.objects.count()
        total_news = News.objects.count()

        # 消息统计
        total_messages = Message.objects.count()

        data = {
            'total_users': total_users,
            'active_users': active_users,
            'total_posts': total_posts,
            'total_comments': total_comments,
            'total_news': total_news,
            'total_messages': total_messages,
            'new_users_today': new_users_today,
            'new_posts_today': new_posts_today,
        }

        serializer = AdminStatsSerializer(data)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def user_trends(self, request):
        """用户增长趋势（最近7天）"""
        trends = []
        today = timezone.now().date()

        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = User.objects.filter(date_joined__date=date).count()
            trends.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })

        return Response({'trends': trends})

    @action(detail=False, methods=['get'])
    def content_stats(self, request):
        """内容统计"""
        # 帖子分类统计
        post_visibility_stats = Post.objects.values('visibility').annotate(
            count=Count('id')
        )

        # 新闻分类统计
        news_category_stats = News.objects.values('category').annotate(
            count=Count('id')
        )

        return Response({
            'post_visibility_stats': list(post_visibility_stats),
            'news_category_stats': list(news_category_stats),
        })
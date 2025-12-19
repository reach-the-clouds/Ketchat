from rest_framework import serializers
from users.models import User, UserProfile
from social.models import Post, Comment, Like, Friendship
from news.models import News
from chat.models import Message, Conversation
from django.db.models import Count, Q
from django.utils import timezone


class AdminUserProfileSerializer(serializers.ModelSerializer):
    """管理员用户档案序列化器"""
    avatar_url = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = UserProfile
        fields = ['nickname', 'gender', 'avatar_url', 'avatar_storage_id', 'bio', 'birthday', 'location']
    
    def get_avatar_url(self, obj):
        """生成头像访问URL"""
        if obj.avatar_storage_id:
            return f"/api/users/avatar/{obj.avatar_storage_id}/"
        return None


class AdminUserListSerializer(serializers.ModelSerializer):
    """管理员用户列表序列化器"""
    profile = AdminUserProfileSerializer(read_only=True)#这是个人
    posts_count = serializers.IntegerField(read_only=True)
    friends_count = serializers.IntegerField(read_only=True)
    
    class Meta:
    # 指定该Meta类关联的模型为User模型
        model = User
    # 指定在序列化或表单中需要包含的字段列表
        fields = [
            'id', 'username', 'email', 'phone', 'role', 
            'is_active', 'date_joined', 'last_login',
            'profile', 'posts_count', 'friends_count'
        ]


class AdminUserDetailSerializer(serializers.ModelSerializer):
    """管理员用户详情序列化器"""
    profile = AdminUserProfileSerializer()
    posts_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    friends_count = serializers.SerializerMethodField()
    messages_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'phone', 'role', 
            'is_active', 'date_joined', 'last_login',
            'profile', 'posts_count', 'comments_count', 
            'friends_count', 'messages_count'
        ]
    
    def get_posts_count(self, obj):
        return Post.objects.filter(user=obj).count()
    
    def get_comments_count(self, obj):
        return Comment.objects.filter(user=obj).count()
    
    def get_friends_count(self, obj):
        return Friendship.objects.filter(
            Q(user=obj) | Q(friend=obj),
            status='accepted'
        ).count()
    
    def get_messages_count(self, obj):
        return Message.objects.filter(sender=obj).count()


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """管理员更新用户序列化器"""
    class Meta:
        model = User
        fields = ['role', 'is_active', 'email', 'phone']


# ==================== 新闻管理序列化器 ====================

class AdminNewsSerializer(serializers.ModelSerializer):
    """管理员新闻序列化器"""
    is_expired = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = News
        fields = [
            'id', 'title', 'content', 'source_url', 'category',
            'author', 'cover_image', 'views_count', 
            'created_at', 'is_expired'
        ]
        read_only_fields = ['views_count', 'created_at']

    def validate_category(self, value):
        mapping = {
            '科技': 'tech',
            '科学': 'science',
            '人工智能': 'ai',
            '其他': 'other'
        }
        return mapping.get(value, value)


# ==================== 帖子管理序列化器 ====================

class AdminPostUserSerializer(serializers.ModelSerializer):
    """帖子作者信息"""
    avatar_url = serializers.SerializerMethodField(read_only=True)
    nickname = serializers.CharField(source='profile.nickname', read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'avatar_url']
    
    def get_avatar_url(self, obj):
        """生成头像访问URL"""
        if hasattr(obj, 'profile') and obj.profile.avatar_storage_id:
            return f"/api/users/avatar/{obj.profile.avatar_storage_id}/"
        return None


class AdminPostSerializer(serializers.ModelSerializer):
    """管理员帖子序列化器"""
    user = AdminPostUserSerializer(read_only=True)

    class Meta:
        model = Post
        fields = [
            'id', 'user', 'content', 'media_metadata', 
            'visibility', 'likes_count', 'comments_count',
            'created_at', 'updated_at'
        ]


class AdminCommentSerializer(serializers.ModelSerializer):
    """管理员评论序列化器"""
    user = AdminPostUserSerializer(read_only=True)
    post_id = serializers.IntegerField(source='post.id', read_only=True)
    
    class Meta:
        model = Comment
        fields = ['id', 'post_id', 'user', 'content', 'parent', 'created_at']


# ==================== 统计数据序列化器 ====================

class AdminStatsSerializer(serializers.Serializer):
    """系统统计数据序列化器"""
    total_users = serializers.IntegerField()
    active_users = serializers.IntegerField()
    total_posts = serializers.IntegerField()
    total_comments = serializers.IntegerField()
    total_news = serializers.IntegerField()
    total_messages = serializers.IntegerField()
    new_users_today = serializers.IntegerField()
    new_posts_today = serializers.IntegerField()


from rest_framework import serializers
from .models import Post, Comment, Like, Friendship, MediaMetadata, Attachment
from users.models import User


class UserSimpleSerializer(serializers.ModelSerializer):
    """简化的用户信息序列化器"""
    nickname = serializers.CharField(source='profile.nickname', read_only=True)
    avatar_url = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'avatar_url']
    
    def get_avatar_url(self, obj):
        """生成头像访问URL"""
        if hasattr(obj, 'profile') and obj.profile.avatar_storage_id:
            return f"/api/users/avatar/{obj.profile.avatar_storage_id}/"
        return None


class CommentSerializer(serializers.ModelSerializer):
    """评论序列化器"""
    user = UserSimpleSerializer(read_only=True)
    replies_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Comment
        fields = ['id', 'post', 'user', 'content', 'parent', 'created_at', 'replies_count']
        read_only_fields = ['id', 'created_at']
    
    def get_replies_count(self, obj):
        return obj.replies.count()


class PostSerializer(serializers.ModelSerializer):
    """动态序列化器"""
    user = UserSimpleSerializer(read_only=True)
    media_metadata_id = serializers.SerializerMethodField()
    media_url = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    recent_comments = serializers.SerializerMethodField()
    
    class Meta:
        model = Post
        fields = ['id', 'user', 'content', 'media_metadata_id', 'media_url', 'visibility', 
                  'likes_count', 'comments_count', 'created_at', 'updated_at', 
                  'is_liked', 'recent_comments']
        read_only_fields = ['id', 'likes_count', 'comments_count', 'created_at', 'updated_at']
    
    def get_media_metadata_id(self, obj):
        """获取媒体元数据ID"""
        return obj.media_metadata_id if obj.media_metadata_id else None

    def get_media_url(self, obj):
        """返回媒体文件URL（优先绝对URL）"""
        try:
            if obj.media_metadata_id and obj.media_metadata and obj.media_metadata.file_url:
                request = self.context.get('request')
                file_url = obj.media_metadata.file_url
                if request:
                    try:
                        return request.build_absolute_uri(file_url)
                    except Exception:
                        return file_url
                return file_url
        except Exception:
            pass
        return None
    
    def get_is_liked(self, obj):
        """判断当前用户是否点赞"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Like.objects.filter(post=obj, user=request.user).exists()
        return False
    
    def get_recent_comments(self, obj):
        """获取最近3条评论"""
        recent = obj.comments.filter(parent__isnull=True)[:3]
        return CommentSerializer(recent, many=True).data


class PostCreateSerializer(serializers.ModelSerializer):
    """动态创建序列化器"""
    media_metadata_id = serializers.IntegerField(required=False, allow_null=True)
    
    class Meta:
        model = Post
        fields = ['content', 'media_metadata_id', 'visibility']


class LikeSerializer(serializers.ModelSerializer):
    """点赞序列化器"""
    user = UserSimpleSerializer(read_only=True)
    
    class Meta:
        model = Like
        fields = ['id', 'post', 'user', 'created_at']
        read_only_fields = ['id', 'created_at']


class FriendshipSerializer(serializers.ModelSerializer):
    """好友关系序列化器"""
    user = UserSimpleSerializer(read_only=True)
    friend = UserSimpleSerializer(read_only=True)
    
    class Meta:
        model = Friendship
        fields = ['id', 'user', 'friend', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class FriendRequestSerializer(serializers.Serializer):
    """好友请求序列化器"""
    friend_id = serializers.IntegerField(help_text='好友用户ID')


class MediaMetadataSerializer(serializers.ModelSerializer):
    """媒体元数据序列化器"""
    class Meta:
        model = MediaMetadata
        fields = ['id', 'file_url', 'file_type', 'mime_type', 'file_size', 
                  'width', 'height', 'duration', 'thumbnail_url', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class AttachmentSerializer(serializers.ModelSerializer):
    """附件序列化器"""
    media_metadata = MediaMetadataSerializer(read_only=True)
    media_metadata_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Attachment
        fields = ['id', 'attachable_type', 'attachable_id', 'media_metadata', 
                  'media_metadata_id', 'sort_order', 'created_at']
        read_only_fields = ['id', 'created_at']


class PostWithAttachmentsSerializer(serializers.ModelSerializer):
    """带附件的动态序列化器"""
    user = UserSimpleSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    recent_comments = serializers.SerializerMethodField()
    attachments = serializers.SerializerMethodField()
    
    class Meta:
        model = Post
        fields = ['id', 'user', 'content', 'media_metadata_id', 'visibility', 
                  'likes_count', 'comments_count', 'created_at', 'updated_at', 
                  'is_liked', 'recent_comments', 'attachments']
        read_only_fields = ['id', 'likes_count', 'comments_count', 'created_at', 'updated_at']
    
    def get_is_liked(self, obj):
        """判断当前用户是否点赞"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Like.objects.filter(post=obj, user=request.user).exists()
        return False
    
    def get_recent_comments(self, obj):
        """获取最近3条评论"""
        recent = obj.comments.filter(parent__isnull=True)[:3]
        return CommentSerializer(recent, many=True).data
    
    def get_attachments(self, obj):
        """获取动态的所有附件"""
        attachments = Attachment.objects.filter(
            attachable_type='post',
            attachable_id=obj.id
        ).select_related('media_metadata')
        return AttachmentSerializer(attachments, many=True).data


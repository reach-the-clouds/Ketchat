from django.db import models
from users.models import User


class MediaMetadata(models.Model):
    """媒体文件元数据表"""
    FILE_TYPE_CHOICES = [
        ('image', '图片'),
        ('video', '视频'),
        ('audio', '音频'),
        ('document', '文档'),
    ]
    
    id = models.BigAutoField(primary_key=True)
    file_url = models.CharField(max_length=255, help_text='文件URL')
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES, help_text='文件类型')
    mime_type = models.CharField(max_length=100, help_text='MIME类型')
    file_size = models.BigIntegerField(help_text='文件大小(字节)')
    width = models.IntegerField(null=True, blank=True, help_text='宽度(像素)')
    height = models.IntegerField(null=True, blank=True, help_text='高度(像素)')
    duration = models.IntegerField(null=True, blank=True, help_text='时长(秒)')
    thumbnail_url = models.CharField(max_length=255, null=True, blank=True, help_text='缩略图URL')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        managed = False
        db_table = 'media_metadata'


class Post(models.Model):
    """用户动态表"""
    VISIBILITY_CHOICES = [
        ('public', '公开'),
        ('friends', '仅好友'),
        ('private', '私密'),
    ]
    
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts', db_column='user_id')
    content = models.CharField(max_length=255, null=True, blank=True, help_text='内容引用ID')
    media_metadata = models.ForeignKey(MediaMetadata, on_delete=models.SET_NULL, null=True, blank=True, db_column='media_metadata_id', help_text='媒体元数据ID')
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, default='public')
    likes_count = models.IntegerField(default=0, help_text='点赞数')
    comments_count = models.IntegerField(default=0, help_text='评论数')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        managed = False
        db_table = 'posts'
        ordering = ['-created_at']
        verbose_name = '用户动态'
        verbose_name_plural = '用户动态'
    
    def __str__(self):
        return f"{self.user.username}的动态 - {self.id}"


class Comment(models.Model):
    """动态评论表"""
    id = models.BigAutoField(primary_key=True)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments', db_column='post_id')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments', db_column='user_id')
    content = models.TextField(help_text='评论内容')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, 
                               related_name='replies', db_column='parent_id', help_text='父评论ID')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        managed = False
        db_table = 'comments'
        ordering = ['created_at']
        verbose_name = '评论'
        verbose_name_plural = '评论'
    
    def __str__(self):
        return f"{self.user.username}的评论 - {self.content[:20]}"


class Like(models.Model):
    """点赞记录表"""
    id = models.BigAutoField(primary_key=True)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes', db_column='post_id')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes', db_column='user_id')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        managed = False
        db_table = 'likes'
        unique_together = ('post', 'user')
        ordering = ['-created_at']
        verbose_name = '点赞'
        verbose_name_plural = '点赞'
    
    def __str__(self):
        return f"{self.user.username}点赞了{self.post.id}"


class Friendship(models.Model):
    """好友关系表"""
    STATUS_CHOICES = [
        ('pending', '待接受'),
        ('accepted', '已接受'),
        ('blocked', '已拉黑'),
    ]
    
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='friendships', db_column='user_id')
    friend = models.ForeignKey(User, on_delete=models.CASCADE, related_name='friend_of', db_column='friend_id')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        managed = False
        db_table = 'friendships'
        unique_together = ('user', 'friend')
        ordering = ['-created_at']
        verbose_name = '好友关系'
        verbose_name_plural = '好友关系'
    
    def __str__(self):
        return f"{self.user.username} -> {self.friend.username} ({self.status})"


class Attachment(models.Model):
    """通用附件关联表 - 支持post/comment/message关联多个媒体文件"""
    ATTACHABLE_TYPE_CHOICES = [
        ('post', '动态'),
        ('comment', '评论'),
        ('message', '消息'),
    ]
    
    id = models.BigAutoField(primary_key=True)
    attachable_type = models.CharField(max_length=50, choices=ATTACHABLE_TYPE_CHOICES, verbose_name='关联类型')
    attachable_id = models.BigIntegerField(verbose_name='关联ID')
    media_metadata = models.ForeignKey(
        MediaMetadata, 
        on_delete=models.CASCADE, 
        db_column='media_metadata_id',
        related_name='attachments',
        verbose_name='媒体元数据'
    )
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        managed = False
        db_table = 'attachments'
        verbose_name = '附件'
        verbose_name_plural = '附件'
        ordering = ['sort_order', 'created_at']
        indexes = [
            models.Index(fields=['attachable_type', 'attachable_id']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_attachable_type_display()}:{self.attachable_id} - 附件{self.id}"

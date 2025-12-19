from django.db import models
from django.conf import settings


class Conversation(models.Model):
    """会话表 - 对应 conversations 表"""
    created_at = models.DateTimeField(auto_now_add=True, db_comment='创建时间')
    updated_at = models.DateTimeField(auto_now=True, db_comment='更新时间')
    conversation_type = models.CharField(
        max_length=10,
        default='normal',
        db_comment='会话类型：normal普通 / private私密'
    )
    last_message_at = models.DateTimeField(null=True, blank=True, db_comment='最后一条消息时间')

    class Meta:
        managed = False
        db_table = 'conversations'
        ordering = ['-last_message_at', '-updated_at']
        indexes = [
            models.Index(fields=['updated_at']),
            models.Index(fields=['last_message_at']),
        ]

    def __str__(self):
        return f"Conversation {self.id}"


class ConversationParticipant(models.Model):
    """会话参与者表 - 对应 conversation_participants 表"""
    conversation = models.ForeignKey(
        Conversation, 
        on_delete=models.CASCADE, 
        related_name='participants',
        db_comment='会话ID'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='conversations',
        db_comment='用户ID'
    )
    unread_count = models.IntegerField(default=0, db_comment='未读消息数')
    last_read_at = models.DateTimeField(null=True, blank=True, db_comment='最后阅读时间')
    joined_at = models.DateTimeField(auto_now_add=True, db_comment='加入时间')
    is_deleted = models.BooleanField(default=False, db_comment='是否删除（软删除）')

    class Meta:
        managed = False
        db_table = 'conversation_participants'
        unique_together = [['conversation', 'user']]
        indexes = [
            models.Index(fields=['user', 'unread_count']),
            models.Index(fields=['conversation']),
        ]

    def __str__(self):
        return f"{self.user.username} in Conversation {self.conversation.id}"


class Message(models.Model):
    """消息表 - 对应 messages 表"""
    MESSAGE_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('file', 'File'),
        ('system', 'System'),
    ]

    conversation = models.ForeignKey(
        Conversation, 
        on_delete=models.CASCADE,
        related_name='messages',
        db_comment='会话ID'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='sent_messages',
        db_comment='发送者ID'
    )
    content = models.TextField(db_comment='消息内容')
    message_type = models.CharField(
        max_length=10, 
        choices=MESSAGE_TYPES, 
        default='text',
        db_comment='消息类型'
    )
    media_url = models.CharField(
        max_length=255, 
        null=True, 
        blank=True,
        db_comment='媒体文件URL（图片/文件）'
    )
    is_recalled = models.BooleanField(default=False, db_comment='是否已撤回')
    created_at = models.DateTimeField(auto_now_add=True, db_comment='发送时间')

    class Meta:
        managed = False
        db_table = 'messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['sender']),
        ]

    def __str__(self):
        return f"Message {self.id} from {self.sender.username}"


class MessageRead(models.Model):
    """消息已读状态表 - 对应 message_reads 表"""
    message = models.ForeignKey(
        Message, 
        on_delete=models.CASCADE,
        related_name='read_receipts',
        db_comment='消息ID'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='message_reads',
        db_comment='用户ID'
    )
    read_at = models.DateTimeField(auto_now_add=True, db_comment='阅读时间')

    class Meta:
        managed = False
        db_table = 'message_reads'
        unique_together = [['message', 'user']]
        indexes = [
            models.Index(fields=['message']),
            models.Index(fields=['user']),
        ]

    def __str__(self):
        return f"{self.user.username} read Message {self.message.id}"

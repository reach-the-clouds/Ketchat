from django.contrib import admin
from .models import Conversation, ConversationParticipant, Message, MessageRead


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """会话管理"""
    list_display = ['id', 'created_at', 'updated_at', 'last_message_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['id']
    ordering = ['-last_message_at', '-updated_at']


@admin.register(ConversationParticipant)
class ConversationParticipantAdmin(admin.ModelAdmin):
    """会话参与者管理"""
    list_display = ['id', 'conversation', 'user', 'unread_count', 'joined_at', 'is_deleted']
    list_filter = ['is_deleted', 'joined_at']
    search_fields = ['user__username', 'conversation__id']
    ordering = ['-joined_at']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """消息管理"""
    list_display = ['id', 'conversation', 'sender', 'message_type', 'is_recalled', 'created_at']
    list_filter = ['message_type', 'is_recalled', 'created_at']
    search_fields = ['sender__username', 'content']
    ordering = ['-created_at']


@admin.register(MessageRead)
class MessageReadAdmin(admin.ModelAdmin):
    """消息已读状态管理"""
    list_display = ['id', 'message', 'user', 'read_at']
    list_filter = ['read_at']
    search_fields = ['user__username', 'message__id']
    ordering = ['-read_at']

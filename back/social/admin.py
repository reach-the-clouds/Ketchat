from django.contrib import admin
from .models import Post, Comment, Like, Friendship, MediaMetadata, Attachment


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'content', 'visibility', 'likes_count', 'comments_count', 'created_at']
    list_filter = ['visibility', 'created_at']
    search_fields = ['user__username', 'content']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'post', 'content', 'parent', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'content']
    readonly_fields = ['created_at']


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'post', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at']


@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'friend', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'friend__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(MediaMetadata)
class MediaMetadataAdmin(admin.ModelAdmin):
    list_display = ['id', 'file_type', 'mime_type', 'file_size', 'created_at']
    list_filter = ['file_type', 'created_at']
    search_fields = ['file_url', 'mime_type']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'attachable_type', 'attachable_id', 'media_metadata', 'sort_order', 'created_at']
    list_filter = ['attachable_type', 'created_at']
    search_fields = ['attachable_id']
    readonly_fields = ['created_at']
    ordering = ['attachable_type', 'attachable_id', 'sort_order']

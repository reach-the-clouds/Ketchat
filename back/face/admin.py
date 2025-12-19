from django.contrib import admin
from .models import FaceData, ContentStorage


@admin.register(FaceData)
class FaceDataAdmin(admin.ModelAdmin):
    """人脸数据管理"""
    
    list_display = ['id', 'user', 'is_primary', 'registered_at', 'last_verified']
    list_filter = ['is_primary', 'registered_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['registered_at', 'last_verified']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('user', 'is_primary')
        }),
        ('人脸数据', {
            'fields': ('face_image_url', 'face_encoding')
        }),
        ('时间信息', {
            'fields': ('registered_at', 'last_verified')
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('user')


@admin.register(ContentStorage)
class ContentStorageAdmin(admin.ModelAdmin):
    """内容存储管理"""
    
    list_display = ['id', 'content_type', 'reference_table', 'reference_id', 'created_at']
    list_filter = ['content_type', 'reference_table', 'created_at']
    search_fields = ['content_type', 'reference_table']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('引用信息', {
            'fields': ('content_type', 'reference_table', 'reference_id')
        }),
        ('内容数据', {
            'fields': ('content', 'binary_content')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at')
        }),
    )

"""
日志模块Admin配置
"""
from django.contrib import admin
from .models import SystemLog


class SystemLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'action_type', 'user', 'ip_address', 'created_at']
    list_filter = ['action_type', 'created_at']
    search_fields = ['action_type', 'description', 'ip_address']
    readonly_fields = ['id', 'user', 'action_type', 'description', 'ip_address', 'user_agent', 'created_at']
    ordering = ['-created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

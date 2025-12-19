from django.contrib import admin
from .models import News


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'category', 'author', 'views_count', 'created_at', 'is_expired']
    list_filter = ['category', 'created_at']
    search_fields = ['title', 'content', 'author']
    readonly_fields = ['views_count', 'created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'category', 'author')
        }),
        ('内容', {
            'fields': ('content', 'cover_image', 'source_url')
        }),
        ('统计', {
            'fields': ('views_count', 'created_at'),
            'classes': ('collapse',)
        }),
    )

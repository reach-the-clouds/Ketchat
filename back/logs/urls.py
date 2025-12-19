"""
日志模块URL配置
"""
from django.urls import path
from .views import FrontendLogView, AdminSystemLogListView, AdminSystemLogDeleteView, AdminSystemLogClearView, AdminSystemLogStatsView

app_name = 'logs'

urlpatterns = [
    path('frontend/', FrontendLogView.as_view(), name='frontend-log'),
    path('admin/', AdminSystemLogListView.as_view(), name='admin-logs'),
    path('admin/stats/', AdminSystemLogStatsView.as_view(), name='admin-logs-stats'),
    path('admin/delete/', AdminSystemLogDeleteView.as_view(), name='admin-logs-delete'),
    path('admin/clear/', AdminSystemLogClearView.as_view(), name='admin-logs-clear'),
]

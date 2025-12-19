from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AdminUserViewSet,
    AdminNewsViewSet,
    AdminPostViewSet,
    AdminCommentViewSet,
    AdminStatsViewSet,
)

# 创建路由器
router = DefaultRouter()

# 注册视图集
router.register(r'users', AdminUserViewSet, basename='admin-users')
router.register(r'news', AdminNewsViewSet, basename='admin-news')
router.register(r'posts', AdminPostViewSet, basename='admin-posts')
router.register(r'comments', AdminCommentViewSet, basename='admin-comments')
router.register(r'stats', AdminStatsViewSet, basename='admin-stats')

urlpatterns = [
    path('', include(router.urls)),
]


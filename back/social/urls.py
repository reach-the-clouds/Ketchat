from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PostViewSet, CommentViewSet, FriendshipViewSet, UserStatsView, ImageUploadView

router = DefaultRouter()
router.register(r'posts', PostViewSet, basename='post')
router.register(r'comments', CommentViewSet, basename='comment')
router.register(r'friendships', FriendshipViewSet, basename='friendship')

urlpatterns = [
    path('', include(router.urls)),
    path('stats/', UserStatsView.as_view(), name='user-stats'),
    path('upload-image/', ImageUploadView.as_view(), name='upload-image'),
]


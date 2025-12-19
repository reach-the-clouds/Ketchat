from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ConversationViewSet, MessageViewSet, ChatFileUploadView, ChatFileDownloadView, ChatFileListView, ChannelsHealthView

router = DefaultRouter()
router.register(r'conversations', ConversationViewSet, basename='conversation')
router.register(r'messages', MessageViewSet, basename='message')

urlpatterns = [
    path('', include(router.urls)),
    path('upload/', ChatFileUploadView.as_view(), name='chat-file-upload'),
    path('file/<int:storage_id>/', ChatFileDownloadView.as_view(), name='chat-file-download'),
    path('files/', ChatFileListView.as_view(), name='chat-file-list'),
    path('channels-health/', ChannelsHealthView.as_view(), name='channels-health'),
]


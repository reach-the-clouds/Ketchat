"""
Django Channels 路由 - 用于 WebSocket 连接
"""
from django.urls import re_path
from .consumers import RealTimeFaceRecognitionConsumer

websocket_urlpatterns = [
    re_path(r'^ws/face/realtime/$', RealTimeFaceRecognitionConsumer.as_asgi()),
]


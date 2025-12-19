"""
ASGI config for back project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'back.settings')

django_asgi_app = get_asgi_application()

# 导入 WebSocket 路由
from face.routing import websocket_urlpatterns as face_websocket_urlpatterns
from chat.routing import websocket_urlpatterns as chat_websocket_urlpatterns

# 合并所有 WebSocket 路由
all_websocket_urlpatterns = face_websocket_urlpatterns + chat_websocket_urlpatterns

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            all_websocket_urlpatterns
        )
    ),
})

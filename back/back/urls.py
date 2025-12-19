"""
URL configuration for back project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, re_path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from django.http import HttpResponse
from django.template import loader
import os
from rest_framework_simplejwt.views import TokenRefreshView

def serve_frontend_assets(request, path):
    file_path = os.path.join(settings.BASE_DIR, '../Front/Front/dist/assets', path)
    return serve(request, path, document_root=os.path.join(settings.BASE_DIR, '../Front/Front/dist/assets'))

def index_view(request):
    """自定义首页视图，不使用缓存"""
    template = loader.get_template('index.html')
    return HttpResponse(template.render({}, request))

urlpatterns = [
    # API路由
    path('api/users/', include('users.urls')),
    path('api/users/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/face/', include('face.urls')),  # 人脸识别模块
    path('api/social/', include('social.urls')),  # 社交模块
    path('api/chat/', include('chat.urls')),  # 消息模块
    path('api/', include('news.urls')),  # 新闻模块
    path('api/logs/', include('logs.urls')),  # 日志模块
    path('api/admin/', include('admin_panel.urls')),  # 管理员面板
    # 前端静态资源
    re_path(r'^assets/(?P<path>.*)$', serve_frontend_assets),
    path('favicon.ico', lambda request: serve(request, 'favicon.ico', 
         document_root=os.path.join(settings.BASE_DIR, '../Front/Front/dist'))),
    # Media files (用户上传的文件)
    re_path(r'^media/(?P<path>.*)$', serve, {
        'document_root': settings.MEDIA_ROOT,
    }),
    # Vue Router catch-all（必须放在最后，排除 api 路径）
    re_path(r'^(?!api/).*$', index_view),
]

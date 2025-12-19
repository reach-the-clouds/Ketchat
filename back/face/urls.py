from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FaceDataViewSet, ProtectedFaceImageView

# 创建路由器
router = DefaultRouter()
router.register(r'data', FaceDataViewSet, basename='facedata')

urlpatterns = [
    path('', include(router.urls)),
    path('image/<int:face_id>/', ProtectedFaceImageView.as_view(), name='protected-face-image'),
]


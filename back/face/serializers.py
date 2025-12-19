from rest_framework import serializers
from .models import FaceData, ContentStorage



class ContentStorageSerializer(serializers.ModelSerializer):
    """内容存储序列化器"""
    
    class Meta:
        model = ContentStorage
        fields = [
            'id', 'content_type', 'reference_table', 'reference_id',
            'content', 'binary_content', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class FaceDataSerializer(serializers.ModelSerializer):
    """人脸数据序列化器"""
    
    username = serializers.CharField(source='user.username', read_only=True)
    face_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = FaceData
        fields = [
            'id', 'user', 'username',
            'face_image_url', 'face_encoding', 'is_primary',
            'registered_at', 'last_verified'
        ]
        read_only_fields = ['id', 'registered_at', 'last_verified']
    
    def get_face_image_url(self, obj):
        """返回人脸图片的API URL（使用 face_id 而不是 storage_id）"""
        if obj.face_image_url:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(f'/api/face/image/{obj.id}/')
            return f'/api/face/image/{obj.id}/'
        return None
    
    def validate(self, attrs):
        """验证数据"""
        user = attrs.get('user')
        is_primary = attrs.get('is_primary', False)
        
        # 如果是创建操作，检查用户是否已有主要人脸
        if is_primary and not self.instance:
            existing_primary = FaceData.objects.filter(user=user, is_primary=True).exists()
            if existing_primary:
                # 自动将其他主要人脸设为非主要
                FaceData.objects.filter(user=user, is_primary=True).update(is_primary=False)
        
        return attrs


class FaceDataListSerializer(serializers.ModelSerializer):

    
    username = serializers.CharField(source='user.username', read_only=True)
    nickname = serializers.SerializerMethodField(read_only=True)
    avatar_url = serializers.SerializerMethodField(read_only=True)
    face_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = FaceData
        fields = [
            'id', 'username', 'nickname', 'avatar_url',
            'face_image_url', 'is_primary', 'registered_at', 'last_verified'
        ]
    
    def get_nickname(self, obj):
        """获取昵称"""
        if hasattr(obj.user, 'profile') and obj.user.profile:
            return obj.user.profile.nickname
        return None
    
    def get_avatar_url(self, obj):
        """生成头像访问URL"""
        if hasattr(obj.user, 'profile') and obj.user.profile and obj.user.profile.avatar_storage_id:
            return f"/api/users/avatar/{obj.user.profile.avatar_storage_id}/"
        return None
    
    def get_face_image_url(self, obj):
        """返回人脸图片的API URL（使用 face_id 而不是 storage_id）"""
        if obj.face_image_url:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(f'/api/face/image/{obj.id}/')
            return f'/api/face/image/{obj.id}/'
        return None


class FaceRegisterSerializer(serializers.Serializer):
    """人脸注册序列化器 - 支持活体检测"""
    
    face_image = serializers.ImageField(help_text='人脸图片文件')
    verify_liveness = serializers.CharField(
        default='true',
        required=False,
        help_text='是否进行活体检测（可选，默认true）'
    )
    
    def validate_face_image(self, value):
        """验证图片大小和格式"""
        # 限制图片大小为 5MB
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError('图片大小不能超过 5MB')
        
        # 验证图片格式
        allowed_formats = ['image/jpeg', 'image/jpg', 'image/png']
        if value.content_type not in allowed_formats:
            raise serializers.ValidationError('只支持 JPG、JPEG、PNG 格式的图片')
        
        return value


class FaceVerifySerializer(serializers.Serializer):
    """人脸识别验证序列化器"""
    
    face_image = serializers.ImageField(help_text='待识别的人脸图片')
    threshold = serializers.FloatField(
        default=0.45,
        min_value=0.0,
        max_value=1.0,
        help_text='识别阈值（距离值，越低越严格。0.45表示相似度需>55%）'
    )


class FaceComparisonSerializer(serializers.Serializer):
    """人脸比对序列化器"""
    
    image1 = serializers.ImageField(help_text='第一张人脸图片')
    image2 = serializers.ImageField(help_text='第二张人脸图片')


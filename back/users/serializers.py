from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'nickname', 'gender', 'avatar_url', 'avatar_storage_id', 'bio', 'birthday', 'location', 'created_at', 'updated_at']
        read_only_fields = ['id', 'avatar_url', 'created_at', 'updated_at']
    
    def get_avatar_url(self, obj):
        """生成头像访问URL"""
        if obj.avatar_storage_id:
            v = int(obj.updated_at.timestamp()) if obj.updated_at else int(obj.created_at.timestamp())
            return f"/api/users/avatar/{obj.avatar_storage_id}/?v={v}"
        return None


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    profile = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone', 'role', 'is_active', 'date_joined', 'profile']
        read_only_fields = ['id', 'date_joined', 'role']


class RegisterSerializer(serializers.ModelSerializer):
    """注册序列化器"""
    nickname = serializers.CharField(required=True, max_length=100)
    password = serializers.CharField(write_only=True, min_length=6, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, min_length=6, style={'input_type': 'password'})
    
    class Meta:
        model = User
        fields = ['username', 'nickname', 'email', 'phone', 'password', 'password_confirm']
    
    def validate(self, data):
        """验证密码是否一致"""
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password_confirm': '两次密码不一致'})
        return data
    
    def validate_username(self, value):
        """验证用户名"""
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('该用户名已被注册')
        return value
    
    def validate_email(self, value):
        """验证邮箱"""
        if value and User.objects.filter(email=value).exists():
            raise serializers.ValidationError('该邮箱已被注册')
        return value
    
    def create(self, validated_data):
        """创建用户"""
        validated_data.pop('password_confirm')
        nickname = validated_data.pop('nickname')  # 提取nickname
        user = User.objects.create_user(**validated_data)
        # 使用用户提供的nickname创建用户档案
        UserProfile.objects.create(user=user, nickname=nickname)
        return user


class LoginSerializer(serializers.Serializer):
    """登录序列化器"""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    
    def validate(self, data):
        """验证登录信息，返回更精确的中文错误提示"""
        username = data.get('username')
        password = data.get('password')

        # 基本必填校验
        if not username and not password:
            raise serializers.ValidationError('请输入用户名和密码')
        if not username:
            raise serializers.ValidationError('请输入用户名')
        if not password:
            raise serializers.ValidationError('请输入密码')

        # 查找用户
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            # 为安全起见，不区分用户名不存在和密码错误
            raise serializers.ValidationError('用户名或密码错误')

        # 账号状态检查（仍然给出明确提示）
        if not user.is_active:
            raise serializers.ValidationError('该账号已被禁用，请联系管理员')

        # 密码校验：错误时也返回通用提示
        if not user.check_password(password):
            raise serializers.ValidationError('用户名或密码错误')

        data['user'] = user
        return data


class ChangePasswordSerializer(serializers.Serializer):
    """修改密码序列化器"""
    old_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    new_password = serializers.CharField(write_only=True, required=True, min_length=6, style={'input_type': 'password'})
    new_password_confirm = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    
    def validate_old_password(self, value):
        """验证旧密码"""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('旧密码错误')
        return value
    
    def validate(self, data):
        """验证新密码"""
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': '两次密码输入不一致'})
        return data
    
    def save(self):
        """保存新密码"""
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


class UpdateContactSerializer(serializers.Serializer):
    """更新联系方式序列化器"""
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    current_password = serializers.CharField(required=False, allow_blank=True, style={'input_type': 'password'})
    
    def validate_email(self, value):
        """验证邮箱"""
        if value:
            user = self.context['request'].user
            if User.objects.filter(email=value).exclude(id=user.id).exists():
                raise serializers.ValidationError('该邮箱已被其他用户使用')
            # 要求已通过验证码，若未配置SMTP则允许使用当前密码确认
            from users.tool import is_verified
            from django.conf import settings
            if not is_verified(email=value):
                host = getattr(settings, 'EMAIL_HOST_USER', '')
                pwd = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
                if not host or not pwd:
                    cp = self.initial_data.get('current_password')
                    if not cp or not user.check_password(cp):
                        raise serializers.ValidationError('请提供当前密码以确认邮箱变更')
                else:
                    raise serializers.ValidationError('请先完成邮箱验证码校验')
        return value
    
    def validate_phone(self, value):
        """验证手机号"""
        if value:
            user = self.context['request'].user
            if User.objects.filter(phone=value).exclude(id=user.id).exists():
                raise serializers.ValidationError('该手机号已被其他用户使用')
            # 要求提供当前密码并校验
            pwd = self.initial_data.get('current_password')
            if not pwd:
                raise serializers.ValidationError('请提供当前密码以确认变更')
            if not user.check_password(pwd):
                raise serializers.ValidationError('当前密码错误')
        return value
    
    def save(self):
        """保存联系方式"""
        user = self.context['request'].user
        # 邮箱变更需要先通过验证码校验
        if 'email' in self.validated_data:
            user.email = self.validated_data['email']
        # 手机号变更需要当前密码确认
        if 'phone' in self.validated_data:
            user.phone = self.validated_data['phone']
        user.save()
        return user


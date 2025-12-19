from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class UserManager(BaseUserManager):
    """自定义用户管理器"""
    
    def create_user(self, username, password=None, email=None, phone=None, **extra_fields):
        """创建普通用户"""
        if not username:
            raise ValueError('用户名不能为空')
        
        user = self.model(
            username=username,
            email=self.normalize_email(email) if email else None,
            phone=phone,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, username, password=None, email=None, **extra_fields):
        """创建超级管理员"""
        extra_fields.setdefault('role', 'admin')
        # 移除 is_staff 和 is_superuser，它们是通过 role 属性动态计算的
        extra_fields.pop('is_staff', None)
        extra_fields.pop('is_superuser', None)
        return self.create_user(username, password, email, **extra_fields)


class User(AbstractBaseUser):
    """用户模型 - 对应数据库users表"""
    
    ROLE_CHOICES = [
        ('admin', '管理员'),
        ('user', '普通用户'),
    ]
    
    id = models.BigAutoField(primary_key=True, verbose_name='用户唯一ID')
    username = models.CharField(max_length=50, unique=True, verbose_name='用户名')
    password = models.CharField(max_length=255, db_column='password_hash', verbose_name='密码')
    email = models.EmailField(max_length=100, blank=True, null=True, verbose_name='邮箱')
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='手机号')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user', verbose_name='用户角色')
    is_active = models.BooleanField(default=True, verbose_name='账号是否启用')
    date_joined = models.DateTimeField(default=timezone.now, verbose_name='注册时间')
    last_login = models.DateTimeField(blank=True, null=True, verbose_name='上次登录时间')
    
    objects = UserManager()
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']
    
    class Meta:
        db_table = 'users'  # 指定数据库中的表名
        verbose_name = '用户'  # 在Django admin界面中显示的单数形式的名称
        verbose_name_plural = '用户'  # 在Django admin界面中显示的复数形式的名称
        managed = False  # 不让Django管理这个表，表示Django不会对此表进行创建、修改或删除操作
    
    def __str__(self):
        return self.username
    
    # 为了兼容Django admin，添加这些属性
    @property
    def is_staff(self):
        return self.role == 'admin'
    
    @property
    def is_superuser(self):
        return self.role == 'admin'
    
    def has_perm(self, perm, obj=None):
        return self.role == 'admin'
    
    def has_module_perms(self, app_label):
        return self.role == 'admin'


class UserProfile(models.Model):
    """用户档案模型 - 对应数据库user_profile表"""
    
    GENDER_CHOICES = [
        ('male', '男'),
        ('female', '女'),
        ('other', '其他'),
    ]
    
    id = models.BigAutoField(primary_key=True, verbose_name='档案ID')
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name='关联用户', db_column='user_id')
    nickname = models.CharField(max_length=100, blank=True, null=True, verbose_name='昵称')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='other', verbose_name='性别')
    avatar_storage_id = models.BigIntegerField(blank=True, null=True, verbose_name='头像存储ID（关联content_storage）')
    bio = models.CharField(max_length=255, blank=True, null=True, verbose_name='个人简介')
    birthday = models.DateField(blank=True, null=True, verbose_name='生日')
    location = models.CharField(max_length=100, blank=True, null=True, verbose_name='所在地')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'user_profile'
        verbose_name = '用户档案'
        verbose_name_plural = '用户档案'
        managed = False  # 不让Django管理这个表
        indexes = [
            models.Index(fields=['nickname']),
            models.Index(fields=['location']),
        ]
    
    def __str__(self):
        return f"{self.user.username}的档案"

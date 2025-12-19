from django.db import models
from django.conf import settings
from django.utils import timezone


class ContentStorage(models.Model):
    """大型内容存储表 - 对应数据库 content_storage 表"""
    
    id = models.BigAutoField(primary_key=True, verbose_name='存储ID')
    content_type = models.CharField(max_length=50, verbose_name='内容类型')
    reference_table = models.CharField(max_length=50, verbose_name='引用表名')
    reference_id = models.BigIntegerField(verbose_name='引用ID')
    content = models.TextField(blank=True, null=True, verbose_name='文本内容')
    binary_content = models.BinaryField(blank=True, null=True, verbose_name='二进制内容')
    file_size = models.BigIntegerField(blank=True, null=True, verbose_name='文件大小（字节）')
    mime_type = models.CharField(max_length=100, blank=True, null=True, verbose_name='MIME类型')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
    # 定义数据库表名
        db_table = 'content_storage'
    # 设置模型的易读名称，单数形式
        verbose_name = '内容存储'
    # 设置模型的易读名称，复数形式
        verbose_name_plural = '内容存储'
    # 设置为False表示Django不会为此模型创建或修改数据库表
        managed = False
    # 设置联合约束，确保content_type、reference_table和reference_id的组合值唯一
        unique_together = [['content_type', 'reference_table', 'reference_id']]
    # 定义数据库索引，提高查询效率
        indexes = [
        # 为content_type字段创建索引
            models.Index(fields=['content_type']),
        # 为reference_table和reference_id字段创建联合索引
            models.Index(fields=['reference_table', 'reference_id']),
        ]
    
    def __str__(self):
        return f"{self.content_type} - {self.reference_table}:{self.reference_id}"


class FaceData(models.Model):
    """人脸数据表 - 对应数据库 face_data 表"""
    
    id = models.BigAutoField(primary_key=True, verbose_name='人脸数据ID')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        db_column='user_id',
        related_name='face_data',
        verbose_name='关联用户'
    )
    face_image_url = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name='人脸图片URL'
    )
    face_encoding = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name='特征向量引用ID（关联content_storage）'
    )
    is_primary = models.BooleanField(default=False, verbose_name='是否为主要人脸')
    registered_at = models.DateTimeField(default=timezone.now, verbose_name='注册时间')
    last_verified = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='上次识别时间'
    )
    
    class Meta:
        db_table = 'face_data'
        verbose_name = '人脸数据'
        verbose_name_plural = '人脸数据'
        managed = False
        indexes = [
            models.Index(fields=['last_verified']),
        ]
    
    def __str__(self):
        primary_text = '主要' if self.is_primary else '备用'
        return f"{self.user.username}的{primary_text}人脸"
    
    def save(self, *args, **kwargs):
        """保存时确保只有一个主要人脸"""
        if self.is_primary:
            # 将该用户的其他人脸设置为非主要
            FaceData.objects.filter(user=self.user, is_primary=True).exclude(id=self.id).update(is_primary=False)
        super().save(*args, **kwargs)

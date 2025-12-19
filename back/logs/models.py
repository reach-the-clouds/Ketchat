"""
日志模块 - 对应数据库 system_logs 表
"""
from django.db import models
from django.conf import settings


class SystemLog(models.Model):
    """系统日志表 - 对应数据库 system_logs 表"""
    
    id = models.BigAutoField(primary_key=True, verbose_name='日志ID')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='user_id',
        related_name='system_logs',
        verbose_name='关联用户'
    )
    action_type = models.CharField(max_length=100, blank=True, null=True, verbose_name='操作类型')
    description = models.TextField(blank=True, null=True, verbose_name='描述信息')
    ip_address = models.CharField(max_length=45, blank=True, null=True, verbose_name='IP地址')
    user_agent = models.CharField(max_length=255, blank=True, null=True, verbose_name='用户代理')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='操作时间')
    
    class Meta:
        managed = False
        db_table = 'system_logs'
        verbose_name = '系统日志'
        verbose_name_plural = '系统日志'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['action_type']),
            models.Index(fields=['created_at']),
            models.Index(fields=['ip_address']),
        ]
    
    def __str__(self):
        return f"[{self.action_type}] {self.created_at}"

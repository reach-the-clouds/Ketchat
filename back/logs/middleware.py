"""
错误日志中间件 - 捕获并记录所有错误到数据库
"""
import logging
from django.utils import timezone
from django.db import connection

logger = logging.getLogger('django.request')


class ErrorLoggingMiddleware:
    """捕获并记录错误到system_logs表"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # 记录4xx和5xx错误
        if response.status_code >= 400:
            self.log_error(request, response)
        
        return response
    
    def log_error(self, request, response):
        """记录错误到数据库"""
        try:
            # 获取用户ID
            user_id = None
            if hasattr(request, 'user') and request.user.is_authenticated:
                user_id = request.user.id
            
            # 获取IP地址
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # 获取User-Agent
            user_agent = request.META.get('HTTP_USER_AGENT', '')[:255]
            
            # 构建错误描述
            action_type = f"HTTP {response.status_code}"
            description = f"{request.method} {request.path} - Status: {response.status_code}"
            
            # 直接使用SQL插入
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO system_logs 
                    (user_id, action_type, description, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [user_id, action_type[:100], description[:1000], ip_address, user_agent, timezone.now()]
                )
        except Exception:
            # 如果记录失败，不要影响应用运行
            pass

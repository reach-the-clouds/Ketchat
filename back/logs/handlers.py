"""
自定义日志处理器 - 将错误日志记录到数据库
"""
import logging
from django.utils import timezone


class DatabaseLogHandler(logging.Handler):
    """将日志记录到system_logs表"""
    
    def emit(self, record):
        try:
            # 延迟导入避免循环依赖
            from django.db import connection
            
            # 获取请求信息
            request = getattr(record, 'request', None)
            user_id = None
            ip_address = None
            user_agent = None
            
            if request:
                # 获取用户ID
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
            
            # 格式化日志消息
            log_message = self.format(record)
            
            # 确定操作类型
            action_type = f"{record.levelname}: {record.name}"
            
            # 直接使用SQL插入，避免模型导入问题
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO system_logs 
                    (user_id, action_type, description, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [user_id, action_type[:100], log_message[:1000], ip_address, user_agent, timezone.now()]
                )
        except Exception:
            # 如果记录失败，不要影响应用运行
            pass

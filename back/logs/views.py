"""
日志API视图
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import connection
from django.db.models import Count
from django.utils.dateparse import parse_datetime
from .models import SystemLog
from admin_panel.permissions import IsAdminUser


class FrontendLogView(APIView):
    """接收前端日志"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """记录前端日志到system_logs表"""
        try:
            data = request.data
            
            # 获取用户信息
            user_id = request.user.id if request.user.is_authenticated else None
            
            # 获取IP地址
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # 获取User-Agent
            user_agent = data.get('userAgent', '')[:255]
            
            # 构建日志信息
            action_type = f"FRONTEND_{data.get('level', 'ERROR')}"
            description = f"{data.get('message', 'Unknown error')}\nURL: {data.get('url', 'Unknown')}"
            
            # 如果有错误详情，添加到描述中
            if data.get('error'):
                error_info = data['error']
                description += f"\nError: {error_info.get('name', '')} - {error_info.get('message', '')}"
            
            # 插入数据库
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO system_logs 
                    (user_id, action_type, description, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [user_id, action_type[:100], description[:1000], ip_address, user_agent, timezone.now()]
                )
            
            return Response({'status': 'success'})
        except Exception as e:
            # 记录失败不影响前端
            return Response({'status': 'error', 'message': str(e)}, status=500)


class AdminSystemLogListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = SystemLog.objects.select_related('user').all()
        start_time = request.query_params.get('start_time')
        end_time = request.query_params.get('end_time')
        action_type = request.query_params.get('action_type')
        user_id = request.query_params.get('user_id')
        ip_address = request.query_params.get('ip')
        keyword = request.query_params.get('search')

        if start_time:
            dt = parse_datetime(start_time)
            if dt:
                qs = qs.filter(created_at__gte=dt)
        if end_time:
            dt = parse_datetime(end_time)
            if dt:
                qs = qs.filter(created_at__lte=dt)
        if action_type:
            qs = qs.filter(action_type__icontains=action_type)
        if user_id:
            try:
                qs = qs.filter(user_id=int(user_id))
            except ValueError:
                qs = qs.none()
        if ip_address:
            qs = qs.filter(ip_address__icontains=ip_address)
        if keyword:
            qs = qs.filter(description__icontains=keyword)

        qs = qs.order_by('-created_at')

        try:
            page = int(request.query_params.get('page', '1'))
            page_size = int(request.query_params.get('page_size', '20'))
        except ValueError:
            page = 1
            page_size = 20

        if page_size <= 0:
            page_size = 20
        if page <= 0:
            page = 1

        total = qs.count()
        start = (page - 1) * page_size
        end = start + page_size
        items = []
        for log in qs[start:end]:
            items.append({
                'id': log.id,
                'action_type': log.action_type,
                'description': log.description,
                'ip_address': log.ip_address,
                'user_agent': log.user_agent,
                'created_at': log.created_at,
                'user': {
                    'id': log.user.id if log.user else None,
                    'username': log.user.username if log.user else None,
                }
            })

        return Response({'count': total, 'results': items})


class AdminSystemLogDeleteView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        ids = request.data.get('ids')
        if not isinstance(ids, list) or not ids:
            return Response({'error': '缺少有效的ids'}, status=400)
        deleted, _ = SystemLog.objects.filter(id__in=ids).delete()
        return Response({'status': 'success', 'deleted_count': deleted})


class AdminSystemLogClearView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request):
        deleted, _ = SystemLog.objects.all().delete()
        return Response({'status': 'success', 'deleted_count': deleted})


class AdminSystemLogStatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = SystemLog.objects.all()

        start_time = request.query_params.get('start_time')
        end_time = request.query_params.get('end_time')
        action_type = request.query_params.get('action_type')
        user_id = request.query_params.get('user_id')
        ip_address = request.query_params.get('ip')
        keyword = request.query_params.get('search')

        from django.utils.dateparse import parse_datetime
        if start_time:
            dt = parse_datetime(start_time)
            if dt:
                qs = qs.filter(created_at__gte=dt)
        if end_time:
            dt = parse_datetime(end_time)
            if dt:
                qs = qs.filter(created_at__lte=dt)
        if action_type:
            qs = qs.filter(action_type__icontains=action_type)
        if user_id:
            try:
                qs = qs.filter(user_id=int(user_id))
            except ValueError:
                qs = qs.none()
        if ip_address:
            qs = qs.filter(ip_address__icontains=ip_address)
        if keyword:
            qs = qs.filter(description__icontains=keyword)

        data = list(
            qs.values('action_type').annotate(count=Count('id')).order_by('-count')
        )
        return Response({'results': data})

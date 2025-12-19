from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db.models import F, Count
from .models import News
from .serializers import NewsSerializer, NewsListSerializer, NewsCreateSerializer


class NewsViewSet(viewsets.ModelViewSet):
    """新闻视图集"""
    queryset = News.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'content', 'author']
    ordering_fields = ['created_at', 'views_count']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """根据不同的action返回不同的序列化器"""
        if self.action == 'list':
            return NewsListSerializer
        elif self.action == 'create':
            return NewsCreateSerializer
        return NewsSerializer

    def get_permissions(self):
        """只有管理员可以创建、更新、删除新闻"""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def list(self, request, *args, **kwargs):
        from django.utils import timezone
        from datetime import timedelta
        
        days_param = request.query_params.get('days')
        all_param = request.query_params.get('all')
        queryset = self.get_queryset()
        if not all_param:
            days = int(days_param) if days_param else 1
            expire_time = timezone.now() - timedelta(days=days)
            queryset = queryset.filter(created_at__gte=expire_time)
        queryset = self.filter_queryset(queryset)
        
        # 支持按分类筛选
        category = request.query_params.get('category')
        if category:
            mapping = {
                '科技': 'tech',
                '科学': 'science',
                '人工智能': 'ai',
                '其他': 'other'
            }
            code = mapping.get(category, category)
            queryset = queryset.filter(category=code)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """获取新闻详情，并增加浏览次数"""
        instance = self.get_object()
        
        # 增加浏览次数
        News.objects.filter(pk=instance.pk).update(views_count=F('views_count') + 1)
        instance.refresh_from_db()
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        pk = instance.pk
        instance.delete()
        return Response({'status': 'success', 'deleted_id': pk}, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def categories(self, request):
        """获取所有新闻分类"""
        from django.utils import timezone
        from datetime import timedelta
        
        expire_time = timezone.now() - timedelta(days=1)
        categories = News.objects.filter(
            created_at__gte=expire_time
        ).values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        return Response(categories)

    @action(detail=False, methods=['get'])
    def hot(self, request):
        """获取热门新闻（按浏览次数排序）"""
        from django.utils import timezone
        from datetime import timedelta
        
        expire_time = timezone.now() - timedelta(days=1)
        hot_news = News.objects.filter(
            created_at__gte=expire_time
        ).order_by('-views_count')[:10]
        
        serializer = NewsListSerializer(hot_news, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], permission_classes=[IsAdminUser])
    def bulk_create(self, request):
        from django.utils import timezone
        from datetime import timedelta
        import json
        from django.utils.encoding import force_str
        payload = None
        try:
            if isinstance(request.data, list):
                payload = request.data
            elif isinstance(request.data, dict):
                if 'news' in request.data and isinstance(request.data['news'], list):
                    payload = request.data['news']
                else:
                    payload = [request.data]
        except Exception:
            payload = None
        if payload is None and request.body:
            try:
                text = force_str(request.body)
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    payload = parsed
                elif isinstance(parsed, dict):
                    if 'news' in parsed and isinstance(parsed['news'], list):
                        payload = parsed['news']
                    else:
                        payload = [parsed]
            except Exception as e:
                return Response({'error': 'Invalid JSON body', 'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        news_list = payload or []
        created_news = []
        updated_news = []
        errors = []
        urls = [n.get('source_url') for n in news_list if isinstance(n, dict) and n.get('source_url')]
        existing_by_url = {n.source_url: n for n in News.objects.filter(source_url__in=urls)}
        titles = [n.get('title') for n in news_list if isinstance(n, dict) and n.get('title')]
        recent_map = {}
        expire_time = timezone.now() - timedelta(days=7)
        for n in News.objects.filter(title__in=titles, created_at__gte=expire_time):
            if n.title not in recent_map:
                recent_map[n.title] = n
        for news_data in news_list:
            try:
                url = news_data.get('source_url') if isinstance(news_data, dict) else None
                title = news_data.get('title') if isinstance(news_data, dict) else None
                existing = None
                if url and url in existing_by_url:
                    existing = existing_by_url[url]
                elif title and title in recent_map:
                    existing = recent_map[title]
                if existing:
                    serializer = NewsCreateSerializer(existing, data=news_data, partial=True)
                    if serializer.is_valid():
                        news = serializer.save()
                        updated_news.append(news)
                        continue
                    else:
                        errors.append({'data': news_data, 'errors': serializer.errors})
                        continue
                serializer = NewsCreateSerializer(data=news_data)
                if serializer.is_valid():
                    news = serializer.save()
                    created_news.append(news)
                else:
                    errors.append({'data': news_data, 'errors': serializer.errors})
            except Exception as e:
                errors.append({'data': news_data, 'errors': str(e)})
        return Response({
            'created': len(created_news),
            'updated': len(updated_news),
            'failed': len(errors),
            'errors': errors,
            'news': NewsSerializer(created_news + updated_news, many=True).data
        }, status=status.HTTP_201_CREATED if (created_news or updated_news) else status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], permission_classes=[IsAdminUser])
    def cleanup(self, request):
        from django.utils import timezone
        from datetime import timedelta
        days = int(request.data.get('days', 7))
        cutoff = timezone.now() - timedelta(days=days)
        deleted_old = News.objects.filter(created_at__lt=cutoff).delete()
        dups = News.objects.exclude(source_url__isnull=True).exclude(source_url='').values('source_url').annotate(count=Count('id')).filter(count__gt=1)
        ids = []
        for d in dups:
            keep_first = list(News.objects.filter(source_url=d['source_url']).order_by('-created_at').values_list('id', flat=True))
            ids.extend(keep_first[1:])
        deleted_dups = News.objects.filter(id__in=ids).delete()
        return Response({
            'deleted_old': deleted_old[0] if isinstance(deleted_old, tuple) else deleted_old,
            'deleted_dups': deleted_dups[0] if isinstance(deleted_dups, tuple) else deleted_dups,
            'remaining': News.objects.count()
        })

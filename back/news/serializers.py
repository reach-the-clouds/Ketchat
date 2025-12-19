from rest_framework import serializers
from .models import News


class NewsSerializer(serializers.ModelSerializer):
    """新闻序列化器"""
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
    # 指定该序列化器关联的模型为News模型
        model = News
    # 指定该序列化器包含的字段列表
        fields = [
            'id', 'title', 'content', 'source_url', 'category',
            'author', 'cover_image', 'views_count', 'created_at', 'is_expired'
        ]
    # 指定该序列化器中的只读字段列表，这些字段只能读取不能修改
        read_only_fields = ['id', 'created_at', 'views_count']


class NewsListSerializer(serializers.ModelSerializer):
    """新闻列表序列化器（简化版，用于列表展示）"""
    is_expired = serializers.BooleanField(read_only=True)
    content_preview = serializers.SerializerMethodField()

    class Meta:
        model = News
        fields = [
            'id', 'title', 'content_preview', 'source_url', 'category',
            'author', 'cover_image', 'views_count', 'created_at', 'is_expired'
        ]
        read_only_fields = ['id', 'created_at', 'views_count']

    def get_content_preview(self, obj):
        """返回内容预览（前150个字符）"""
        if len(obj.content) > 150:
            return obj.content[:150] + '...'
        return obj.content


class NewsCreateSerializer(serializers.ModelSerializer):
    """创建新闻序列化器"""
    class Meta:
        model = News
        fields = ['title', 'content', 'source_url', 'category', 'author', 'cover_image']

    def validate_title(self, value):
        """验证标题"""
        if len(value) < 5:
            raise serializers.ValidationError('标题至少需要5个字符')
        return value

    def validate_content(self, value):
        """验证内容"""
        if len(value) < 20:
            raise serializers.ValidationError('内容至少需要20个字符')
        return value

    def validate_category(self, value):
        mapping = {
            '科技': 'tech',
            '科学': 'science',
            '人工智能': 'ai',
            '其他': 'other'
        }
        return mapping.get(value, value)


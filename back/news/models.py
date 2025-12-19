from django.db import models


class News(models.Model):
    """新闻表 - 对应 news 表"""
    CATEGORY_CHOICES = [
        ('tech', 'Technology'),
        ('science', 'Science'),
        ('ai', 'Artificial Intelligence'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=200, db_comment='新闻标题')
    content = models.TextField(db_comment='新闻内容')
    source_url = models.URLField(max_length=255, null=True, blank=True, db_comment='来源链接')
    category = models.CharField(
        max_length=10,
        choices=CATEGORY_CHOICES,
        default='other',
        db_comment='新闻分类'
    )
    author = models.CharField(max_length=100, null=True, blank=True, db_comment='作者')
    cover_image = models.URLField(max_length=255, null=True, blank=True, db_comment='封面图片')
    views_count = models.IntegerField(default=0, db_comment='浏览次数')
    created_at = models.DateTimeField(auto_now_add=True, db_comment='发布时间')

    class Meta:
        managed = False
        db_table = 'news'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = '新闻'
        verbose_name_plural = '新闻列表'

    def __str__(self):
        return self.title

    @property
    def is_expired(self):
        """检查新闻是否过期（超过1天）"""
        from django.utils import timezone
        from datetime import timedelta
        return timezone.now() > self.created_at + timedelta(days=1)

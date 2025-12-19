"""
管理命令：将文件系统中的头像迁移到数据库

使用方法：
    python manage.py migrate_avatars_to_db
    
可选参数：
    --dry-run: 仅显示将要迁移的头像，不实际执行
    --delete-files: 迁移成功后删除原文件
"""

from django.core.management.base import BaseCommand
from django.conf import settings
from users.models import UserProfile
from face.models import ContentStorage
import os
import mimetypes


class Command(BaseCommand):
    help = '将文件系统中的用户头像迁移到数据库'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='仅显示将要迁移的头像，不实际执行',
        )
        parser.add_argument(
            '--delete-files',
            action='store_true',
            help='迁移成功后删除原文件',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        delete_files = options['delete_files']
        
        self.stdout.write(self.style.SUCCESS('开始迁移头像...'))
        
        if dry_run:
            self.stdout.write(self.style.WARNING('【预览模式】不会实际执行迁移'))
        
        # 查找所有有 avatar_url 但没有 avatar_storage_id 的用户档案
        # 注意：如果字段已经改名，需要先保留旧字段或使用原始SQL
        try:
            # 尝试访问 avatar_url 字段
            profiles = UserProfile.objects.filter(
                avatar_url__isnull=False
            ).exclude(avatar_url='')
        except Exception as e:
            self.stdout.write(self.style.ERROR(
                f'无法访问 avatar_url 字段，可能已被删除。错误：{e}'
            ))
            self.stdout.write(self.style.WARNING(
                '如果数据库结构已更新，请忽略此错误。'
            ))
            return
        
        total = profiles.count()
        self.stdout.write(f'找到 {total} 个需要迁移的头像')
        
        if total == 0:
            self.stdout.write(self.style.SUCCESS('没有需要迁移的头像'))
            return
        
        success_count = 0
        error_count = 0
        
        for profile in profiles:
            try:
                # 获取文件路径
                avatar_url = profile.avatar_url
                
                # 移除 /media/ 前缀
                if avatar_url.startswith('/media/'):
                    file_path = avatar_url.replace('/media/', '')
                else:
                    file_path = avatar_url
                
                full_path = os.path.join(settings.MEDIA_ROOT, file_path)
                
                if not os.path.exists(full_path):
                    self.stdout.write(self.style.WARNING(
                        f'⚠️  用户 {profile.user.username}: 文件不存在 {full_path}'
                    ))
                    error_count += 1
                    continue
                
                # 读取文件
                with open(full_path, 'rb') as f:
                    binary_data = f.read()
                
                # 获取MIME类型
                mime_type, _ = mimetypes.guess_type(full_path)
                if not mime_type:
                    mime_type = 'image/jpeg'  # 默认类型
                
                file_size = len(binary_data)
                
                if dry_run:
                    self.stdout.write(
                        f'📋 用户 {profile.user.username}: {file_path} '
                        f'({file_size / 1024:.1f} KB, {mime_type})'
                    )
                    success_count += 1
                    continue
                
                # 创建或更新 ContentStorage
                storage, created = ContentStorage.objects.update_or_create(
                    content_type='avatar',
                    reference_table='user_profile',
                    reference_id=profile.id,
                    defaults={
                        'content': mime_type,
                        'binary_content': binary_data
                    }
                )
                
                # 更新 profile
                profile.avatar_storage_id = storage.id
                profile.save()
                
                action = '创建' if created else '更新'
                self.stdout.write(self.style.SUCCESS(
                    f'✅ 用户 {profile.user.username}: {action}存储记录 '
                    f'(ID: {storage.id}, {file_size / 1024:.1f} KB)'
                ))
                
                # 删除原文件（如果指定）
                if delete_files:
                    os.remove(full_path)
                    self.stdout.write(f'   🗑️  已删除原文件: {full_path}')
                
                success_count += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f'❌ 用户 {profile.user.username}: 迁移失败 - {str(e)}'
                ))
                error_count += 1
        
        # 总结
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(f'总计: {total}')
        self.stdout.write(self.style.SUCCESS(f'成功: {success_count}'))
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f'失败: {error_count}'))
        
        if dry_run:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING(
                '这是预览模式，没有实际执行迁移。'
            ))
            self.stdout.write(
                '要实际执行迁移，请运行: python manage.py migrate_avatars_to_db'
            )
        elif success_count > 0:
            self.stdout.write('')
            self.stdout.write(self.style.SUCCESS('✨ 迁移完成！'))
            if not delete_files:
                self.stdout.write(self.style.WARNING(
                    '原文件仍保留在文件系统中。如需删除，请添加 --delete-files 参数'
                ))


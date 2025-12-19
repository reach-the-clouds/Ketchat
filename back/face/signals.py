"""
人脸数据信号处理器
用于在 FaceData 删除时自动清理相关的 ContentStorage 记录
"""

from django.db.models.signals import pre_delete
from django.dispatch import receiver
from .models import FaceData, ContentStorage


@receiver(pre_delete, sender=FaceData)
def cleanup_face_storage(sender, instance, **kwargs):
    """
    在删除 FaceData 时自动清理相关的 ContentStorage 记录
    
    这个信号处理器会：
    1. 删除相关的人脸图片存储
    2. 删除相关的人脸编码存储
    
    Args:
        sender: FaceData model
        instance: 要删除的 FaceData 对象
        **kwargs: 其他参数
    """
    try:
        # 删除人脸图片存储
        if instance.face_image_url:
            try:
                image_storage = ContentStorage.objects.get(
                    id=int(instance.face_image_url),
                    content_type='face_image',
                    reference_table='face_data',
                    reference_id=instance.id
                )
                image_storage.delete()
            except (ContentStorage.DoesNotExist, ValueError):
                pass
        
        # 删除人脸编码存储
        if instance.face_encoding:
            try:
                encoding_storage = ContentStorage.objects.get(
                    id=int(instance.face_encoding),
                    content_type='face_encoding',
                    reference_table='face_data',
                    reference_id=instance.id
                )
                encoding_storage.delete()
            except (ContentStorage.DoesNotExist, ValueError):
                pass
    
    except Exception as e:
        # 日志记录错误但不中断删除过程
        import logging
        logger = logging.getLogger(__name__)
        logger.error(
            f"Failed to cleanup ContentStorage for FaceData {instance.id}: {str(e)}"
        )

from django.apps import AppConfig


class FaceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'face'
    verbose_name = '人脸识别模块'
    
    def ready(self):
        """应用启动时注册信号处理器"""
        import face.signals  # noqa
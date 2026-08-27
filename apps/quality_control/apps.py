from django.apps import AppConfig


class QualityControlConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.quality_control'
    verbose_name = 'Quality Control'

    def ready(self):
        import apps.quality_control.signals

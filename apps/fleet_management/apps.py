from django.apps import AppConfig


class FleetManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.fleet_management'
    verbose_name = 'Fleet Management'

    def ready(self):
        import apps.fleet_management.signals

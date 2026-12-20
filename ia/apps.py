from django.apps import AppConfig


class IaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ia'
    verbose_name = 'Service IA'

    def ready(self):
        from . import signaux, taches  # noqa: F401  (task types, re-indexing)

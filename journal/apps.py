from django.apps import AppConfig


class JournalConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'journal'
    verbose_name = 'Journal des actions'

    def ready(self):
        from . import signaux  # noqa: F401  (logins, failed logins, role changes)

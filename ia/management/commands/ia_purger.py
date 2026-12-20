"""Delete finished AI tasks older than N days (item 34, data minimisation)."""

from django.core.management.base import BaseCommand

from ia.qualite import CONSERVATION_TACHES_JOURS, purger_taches


class Command(BaseCommand):
    help = 'Supprime les tâches IA terminées plus anciennes que --jours (90 par défaut).'

    def add_arguments(self, parser):
        parser.add_argument('--jours', type=int, default=CONSERVATION_TACHES_JOURS)

    def handle(self, *args, jours, **options):
        self.stdout.write(self.style.SUCCESS(f'{purger_taches(jours)} tâche(s) IA supprimée(s).'))

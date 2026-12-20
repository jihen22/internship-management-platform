"""AI worker: runs the queued AI tasks in its own process (item 24).

    python manage.py ia_worker            # runs until stopped (Ctrl+C)
    python manage.py ia_worker --once     # runs the waiting tasks, then stops
"""

import time

from django.core.management.base import BaseCommand

from ia import file


class Command(BaseCommand):
    help = "Exécute les tâches IA en attente (service IA asynchrone)."

    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true', help="Traite la file puis s'arrête.")
        parser.add_argument('--pause', type=float, default=2.0, help='Secondes entre deux passages.')

    def handle(self, *args, once=False, pause=2.0, **options):
        file.reprendre_bloquees()
        total = 0
        while True:
            faites = file.executer_en_attente()
            total += faites
            if faites:
                self.stdout.write(f'{faites} tâche(s) IA exécutée(s).')
            if once:
                break
            try:
                time.sleep(pause)
            except KeyboardInterrupt:  # pragma: no cover
                break
        self.stdout.write(self.style.SUCCESS(f'Terminé : {total} tâche(s).'))

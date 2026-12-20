"""Export the anonymised datasets for the AI models (item 9)."""

from django.core.management.base import BaseCommand

from ia.donnees import JEUX, exporter


class Command(BaseCommand):
    help = "Exporte les jeux de données anonymisés (candidatures, projets) en CSV."

    def add_arguments(self, parser):
        parser.add_argument('jeux', nargs='*', help=f"Parmi {', '.join(JEUX)} (par défaut : tous).")

    def handle(self, *args, jeux=None, **options):
        from django.core.management.base import CommandError
        inconnus = set(jeux or []) - set(JEUX)
        if inconnus:
            raise CommandError(f"Jeu(x) inconnu(s) : {', '.join(sorted(inconnus))}")
        for nom in jeux or list(JEUX):
            jeu = exporter(nom)
            self.stdout.write(self.style.SUCCESS(f'{nom} : {jeu.nb_lignes} lignes → {jeu.fichier.path}'))

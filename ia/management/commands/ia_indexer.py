"""Compute skills and vectors of every offer, CV and student now (item 25)."""

from django.core.management.base import BaseCommand

from ia.indexation import indexer_tout


class Command(BaseCommand):
    help = "Indexe pour l'IA toutes les offres, candidatures (CV) et profils étudiants."

    def handle(self, *args, **options):
        n = indexer_tout()
        self.stdout.write(self.style.SUCCESS(
            f"Indexé : {n['offres']} offres, {n['candidatures']} candidatures, {n['etudiants']} étudiants."))

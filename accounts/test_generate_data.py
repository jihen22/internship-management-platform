"""Tests for the bulk demo-data generator kept from the generate_data branch."""
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.test import TestCase

from accounts.models import ProfilEncadrantPro, User
from offres.models import Offre
from pfe.models import ProjetPFE
from soutenances.models import Soutenance

OPTIONS = {
    'students': 20, 'acad': 3, 'pro': 4, 'jury': 3,
    'seed': 42, 'password': 'demo1234',
}


class GenerateDataCommandTests(TestCase):
    """Generated data matches the current models and stays idempotent."""

    def _generate(self, credentials):
        call_command('generate_data', credentials=str(credentials), stdout=StringIO(), **OPTIONS)

    def test_generated_defenses_use_rooms_and_slots(self):
        with TemporaryDirectory() as tmp:
            self._generate(Path(tmp) / 'credentials.csv')

        self.assertEqual(User.objects.filter(role=User.Role.ETUDIANT).count(), 20)
        self.assertEqual(User.objects.filter(role=User.Role.ENCADRANT_PRO).count(), 4)

        defenses = list(Soutenance.objects.all())
        self.assertTrue(defenses, 'the chosen seed should generate defenses')
        for defense in defenses:
            self.assertIsNotNone(defense.salle_id)
            self.assertIsNotNone(defense.creneau_id)
            self.assertEqual(defense.creneau.fin - defense.creneau.debut, timedelta(hours=1))

    def test_generated_offers_name_their_supervisor_company(self):
        with TemporaryDirectory() as tmp:
            self._generate(Path(tmp) / 'credentials.csv')

        for pro in User.objects.filter(role=User.Role.ENCADRANT_PRO):
            self.assertTrue(ProfilEncadrantPro.objects.filter(user=pro).exists())
        for offre in Offre.objects.filter(status=Offre.Status.PUBLIEE):
            self.assertTrue(offre.entreprise, f'no company on offer {offre.pk}')

    def test_projects_keep_the_domain_of_their_offer(self):
        with TemporaryDirectory() as tmp:
            self._generate(Path(tmp) / 'credentials.csv')

        for projet in ProjetPFE.objects.exclude(offre=None):
            self.assertEqual(projet.domaine, projet.offre.domaine)

    def test_running_twice_does_not_duplicate_anything(self):
        with TemporaryDirectory() as tmp:
            credentials = Path(tmp) / 'credentials.csv'
            self._generate(credentials)
            counts = (
                User.objects.count(), Offre.objects.count(),
                ProjetPFE.objects.count(), Soutenance.objects.count(),
            )
            self._generate(credentials)
            self.assertEqual(
                (User.objects.count(), Offre.objects.count(),
                 ProjetPFE.objects.count(), Soutenance.objects.count()),
                counts,
            )

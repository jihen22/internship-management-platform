"""Item 37: production settings and health check."""

import os
import subprocess
import sys
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from crud import env

BASE = Path(__file__).resolve().parent.parent


class LectureEnvTests(TestCase):
    def test_booleen(self):
        self.assertTrue(env.booleen('X', environ={'X': 'True'}))
        self.assertFalse(env.booleen('X', environ={'X': '0'}))
        self.assertTrue(env.booleen('X', defaut=True, environ={}))

    def test_liste(self):
        self.assertEqual(env.liste('H', environ={'H': 'a.com, b.com ,'}), ['a.com', 'b.com'])
        self.assertEqual(env.liste('H', ['x'], environ={}), ['x'])

    def test_fichier_env(self):
        import tempfile
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / '.env'
            chemin.write_text('# commentaire\nTEST_PFE_CLE="valeur"\n', encoding='utf-8')
            os.environ.pop('TEST_PFE_CLE', None)
            env.charger_fichier_env(chemin)
            self.assertEqual(os.environ.pop('TEST_PFE_CLE'), 'valeur')


def _check_deploy(variables):
    environ = {k: v for k, v in os.environ.items() if not k.startswith('DJANGO_')}
    environ.update(variables)
    return subprocess.run(
        [sys.executable, 'manage.py', 'check', '--deploy', '--fail-level', 'WARNING'],
        cwd=BASE, env=environ, capture_output=True, text=True, timeout=120,
    )


class CheckDeployTests(TestCase):
    def test_production_passe_check_deploy(self):
        res = _check_deploy({
            'DJANGO_DEBUG': '0',
            'DJANGO_SECRET_KEY': 'x' * 60 + 'Ab3$%^&*()',
            'DJANGO_ALLOWED_HOSTS': 'demo.pythonanywhere.com',
            'DJANGO_HSTS_SECONDS': '3600',
        })
        sortie = res.stdout + res.stderr
        self.assertEqual(res.returncode, 0, sortie)
        # Only the HSTS-preload/subdomain notes may remain, never a real warning.
        self.assertNotIn('security.W004', sortie)
        self.assertNotIn('security.W008', sortie)

    def test_production_sans_cle_refuse_de_demarrer(self):
        res = _check_deploy({'DJANGO_DEBUG': '0'})
        self.assertNotEqual(res.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY', res.stdout + res.stderr)


class SanteEtMediaTests(TestCase):
    def test_sante(self):
        rep = self.client.get(reverse('sante'))
        self.assertEqual(rep.status_code, 200)
        self.assertEqual(rep.json(), {'application': 'ok', 'base': 'ok'})

    def test_media_exige_connexion(self):
        import tempfile
        with tempfile.TemporaryDirectory() as dossier, override_settings(MEDIA_ROOT=dossier):
            (Path(dossier) / 'cv.pdf').write_bytes(b'%PDF-1.4 demo')
            url = '/media/cv.pdf'
            self.assertEqual(self.client.get(url).status_code, 302)
            user = User.objects.create_user('lecteur', password='x', role=User.Role.ETUDIANT)
            self.client.force_login(user)
            rep = self.client.get(url)
            self.assertEqual(rep.status_code, 200)
            self.assertEqual(b''.join(rep.streaming_content), b'%PDF-1.4 demo')

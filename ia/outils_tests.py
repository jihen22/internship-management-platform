"""Helpers for the AI tests: demo users, offers, CV files (no real data)."""

import io
import zipfile

from django.core.files.base import ContentFile

from accounts.models import Domaine, ProfilEtudiant, User


def pdf_texte(lignes):
    """A minimal valid one-page PDF containing ``lignes`` as text."""
    flux = 'BT /F1 11 Tf 50 780 Td 14 TL ' + ' '.join(
        '(' + l.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)') + ") '" for l in lignes) + ' ET'
    objets = [
        '<< /Type /Catalog /Pages 2 0 R >>',
        '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R '
        '/Resources << /Font << /F1 5 0 R >> >> >>',
        f'<< /Length {len(flux.encode("latin-1"))} >>\nstream\n{flux}\nendstream',
        '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
    ]
    sortie = io.BytesIO()
    sortie.write(b'%PDF-1.4\n')
    positions = []
    for i, obj in enumerate(objets, 1):
        positions.append(sortie.tell())
        sortie.write(f'{i} 0 obj\n{obj}\nendobj\n'.encode('latin-1'))
    xref = sortie.tell()
    sortie.write(f'xref\n0 {len(objets) + 1}\n0000000000 65535 f \n'.encode())
    for p in positions:
        sortie.write(f'{p:010d} 00000 n \n'.encode())
    sortie.write(f'trailer\n<< /Size {len(objets) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return sortie.getvalue()


def docx_texte(texte):
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, 'w') as z:
        z.writestr('word/document.xml', f'<w:document><w:body><w:p><w:r><w:t>{texte}</w:t></w:r></w:p></w:body></w:document>')
    return sortie.getvalue()


def etudiant(nom='etu', competences='', **profil):
    user = User.objects.create_user(nom, password='x', role=User.Role.ETUDIANT, first_name=nom.title())
    p, _ = ProfilEtudiant.objects.get_or_create(user=user)
    p.competences = competences
    for k, v in profil.items():
        setattr(p, k, v)
    p.save()
    return User.objects.get(pk=user.pk)  # fresh: no stale cached profile


def encadrant_pro(nom='pro'):
    return User.objects.create_user(nom, password='x', role=User.Role.ENCADRANT_PRO)


def offre(pro, titre, competences='', description='', domaine=Domaine.GENIE_LOGICIEL, publiee=True, **extra):
    from offres.models import Offre
    o = Offre.objects.create(
        titre=titre, description=description or titre, competences=competences, encadrant_pro=pro,
        domaine=domaine, status=Offre.Status.PUBLIEE if publiee else Offre.Status.BROUILLON, **extra)
    return o


def candidature(user, offre_, texte_cv, lettre='Motivé.', status=None):
    from candidatures.models import Candidature
    c = Candidature(etudiant=user, offre=offre_, lettre_motivation=lettre)
    if status:
        c.status = status
    c.cv.save(f'cv_{user.username}_{offre_.pk}.txt', ContentFile(texte_cv.encode('utf-8')), save=False)
    c.save()
    return c


class MediaTemporaireMixin:
    """Uploaded files go to a temporary folder, removed after the test class."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        from django.test import override_settings
        cls._media = tempfile.mkdtemp(prefix='pfe-ia-')
        cls._media_override = override_settings(MEDIA_ROOT=cls._media, PFE_IA_MODE='worker')
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        import shutil
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

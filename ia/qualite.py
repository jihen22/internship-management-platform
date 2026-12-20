"""Quality and privacy of the AI data (item 34): datasets, indexing, retention."""

from datetime import timedelta

from django.utils import timezone

from .models import ControleQualite, TacheIA, Vecteur
from .moteur import qualite
from .moteur.vecteurs import backend_actif

CV_ILLISIBLE = 50  # characters: below this, the CV gave the AI (almost) nothing
CONSERVATION_TACHES_JOURS = 90


def controler_jeux():
    """Check every dataset (without exporting it) and store the results."""
    from .donnees import JEUX, preparer
    controles = []
    for nom in JEUX:
        lignes, checks = preparer(nom)
        controles.append(ControleQualite.objects.create(
            jeu=nom, statut=qualite.statut(checks), verifications=checks, nb_lignes=len(lignes)))
    return controles


def couverture_indexation():
    """How much of the platform the AI has read, and how well."""
    from candidatures.models import Candidature
    from offres.models import Offre
    actif = backend_actif().nom
    vecs = Vecteur.objects.all()
    cv = vecs.filter(cible_type=Vecteur.Cible.CANDIDATURE)
    return {
        'offres': (vecs.filter(cible_type=Vecteur.Cible.OFFRE).count(), Offre.objects.count()),
        'candidatures': (cv.count(), Candidature.objects.count()),
        'cv_illisibles': cv.filter(nb_caracteres__lt=CV_ILLISIBLE).count(),
        'perimes': vecs.exclude(backend=actif).count(),
        'backend': actif,
    }


def purger_taches(jours=CONSERVATION_TACHES_JOURS):
    """Delete finished AI tasks older than ``jours`` days (data minimisation)."""
    limite = timezone.now() - timedelta(days=jours)
    n, _ = TacheIA.objects.filter(statut__in=[TacheIA.Statut.TERMINEE, TacheIA.Statut.ECHEC],
                                  date_creation__lt=limite).delete()
    return n

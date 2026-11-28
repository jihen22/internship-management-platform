"""Figures for the admin analytics page (backlog item 35).

Everything here is computed from the platform's own data. Predictive indicators
are an AI feature: :func:`indicateurs_predictifs` is the empty extension point the
``ia`` app will fill (items 31 and 35), as CLAUDE.md requires for mixed items.
"""

from datetime import datetime, time, timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from candidatures.models import Candidature
from offres.models import Offre
from pfe.charge import ETATS_ACTIFS, annoter_charge, niveau
from pfe.models import ProjetPFE
from soutenances.models import Soutenance

from .models import Domaine, User

PERIODES = (3, 6, 12)
MOIS_FR = ('janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin',
           'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.')
TRANCHES_NOTES = ((0, 8), (8, 10), (10, 12), (12, 14), (14, 16), (16, 20.01))


def _barres(lignes):
    """Add ``pourcentage`` (bar length relative to the largest value) to each row."""
    maximum = max((ligne['valeur'] for ligne in lignes), default=0)
    for ligne in lignes:
        ligne['pourcentage'] = round(ligne['valeur'] * 100 / maximum) if maximum else 0
    return lignes


def _mois_precedents(nombre, aujourd_hui=None):
    """First day of the ``nombre`` last months, oldest first (current month included)."""
    jour = (aujourd_hui or timezone.localdate()).replace(day=1)
    mois = []
    for _ in range(nombre):
        mois.append(jour)
        jour = (jour - timedelta(days=1)).replace(day=1)
    return list(reversed(mois))


def candidatures_par_mois(nombre=6):
    mois = _mois_precedents(nombre)
    debut = timezone.make_aware(datetime.combine(mois[0], time.min))
    comptes = {
        timezone.localtime(ligne['mois']).date(): ligne['n']
        for ligne in Candidature.objects.filter(date_candidature__gte=debut)
        .annotate(mois=TruncMonth('date_candidature'))
        .values('mois').annotate(n=Count('pk')).order_by()
    }
    return _barres([
        {'libelle': f"{MOIS_FR[m.month - 1]} {m:%Y}", 'valeur': comptes.get(m, 0)}
        for m in mois
    ])


def pipeline_pfe():
    comptes = dict(ProjetPFE.objects.order_by().values('status').annotate(n=Count('pk')).values_list('status', 'n'))
    return _barres([
        {'libelle': statut.label, 'code': statut.value, 'valeur': comptes.get(statut.value, 0)}
        for statut in ProjetPFE.Status
    ])


def _par_domaine(queryset):
    comptes = dict(queryset.order_by().values('domaine').annotate(n=Count('pk')).values_list('domaine', 'n'))
    lignes = [{'libelle': d.label, 'valeur': comptes.get(d.value, 0)} for d in Domaine]
    if comptes.get(''):
        lignes.append({'libelle': 'Non précisé', 'valeur': comptes['']})
    return _barres(lignes)


def projets_par_domaine():
    return _par_domaine(ProjetPFE.objects.all())


def offres_par_domaine():
    return _par_domaine(Offre.objects.filter(status=Offre.Status.PUBLIEE))


def distribution_moyennes():
    moyennes = [
        float(m) for m in Soutenance.objects.annotate(m=Avg('notes__note'))
        .filter(m__isnull=False).values_list('m', flat=True)
    ]
    lignes = []
    for bas, haut in TRANCHES_NOTES:
        borne = 20 if haut > 20 else haut
        lignes.append({
            'libelle': f"{bas:g}–{borne:g}",
            'valeur': sum(1 for m in moyennes if bas <= m < haut),
        })
    return _barres(lignes), moyennes


def charge_encadrants():
    encadrants = annoter_charge(
        User.objects.filter(role=User.Role.ENCADRANT_ACAD, is_active=True)
    ).order_by('-charge_active', 'last_name', 'username')
    lignes = []
    for e in encadrants:
        taux = round(e.charge_active * 100 / e.capacite_encadrement) if e.capacite_encadrement else 0
        lignes.append({'encadrant': e, 'actifs': e.charge_active, 'capacite': e.capacite_encadrement,
                       'taux': taux, 'jauge': min(taux, 100), 'niveau': niveau(taux)})
    return lignes


def indicateurs_cles():
    maintenant = timezone.now()
    candidatures = Candidature.objects.all()
    decidees = candidatures.exclude(status=Candidature.Status.EN_ATTENTE).count()
    acceptees = candidatures.filter(status=Candidature.Status.ACCEPTEE).count()
    plus_ancienne = (
        Offre.objects.filter(status=Offre.Status.EN_VALIDATION).order_by('date_creation')
        .values_list('date_creation', flat=True).first()
    )
    _, moyennes = distribution_moyennes()
    return {
        'offres_publiees': Offre.objects.filter(status=Offre.Status.PUBLIEE).count(),
        'candidatures': candidatures.count(),
        'candidatures_30j': candidatures.filter(date_candidature__gte=maintenant - timedelta(days=30)).count(),
        'taux_acceptation': round(acceptees * 100 / decidees) if decidees else None,
        'projets_actifs': ProjetPFE.objects.filter(status__in=ETATS_ACTIFS).count(),
        'projets_en_attente': ProjetPFE.objects.filter(status=ProjetPFE.Status.EN_ATTENTE).count(),
        'soutenances_a_venir': Soutenance.objects.filter(creneau__debut__gte=maintenant).count(),
        'moyenne_generale': round(sum(moyennes) / len(moyennes), 2) if moyennes else None,
        'attente_validation_jours': (maintenant - plus_ancienne).days if plus_ancienne else None,
    }


def indicateurs_predictifs():
    """AI extension point (empty for now).

    The ``ia`` app will return a list of dicts such as
    ``{'libelle': ..., 'valeur': ..., 'confiance': ..., 'explication': ...}``
    (delay risk, expected placement rate, ...). Until then: nothing to show.
    """
    return []

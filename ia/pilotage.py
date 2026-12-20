"""AI indicators for the admin analytics page (item 35 extension point, items 28, 31, 32)."""

from django.db.models import Avg

from .models import AlerteAnomalie, ResultatIA
from .risque import annoter


def indicateurs():
    from pfe.models import ProjetPFE
    actifs = list(ProjetPFE.objects.filter(status__in=['EN_COURS', 'TERMINE'])
                  .select_related('evaluation_stage').prefetch_related('livrables', 'historique'))
    annoter(actifs)
    risques = [p for p in actifs if p.risque and p.risque['niveau'] != 'faible']
    eleves = sum(1 for p in risques if p.risque['niveau'] == 'élevé')
    a_verifier = AlerteAnomalie.objects.filter(statut=AlerteAnomalie.Statut.A_VERIFIER).count()
    pertinence = ResultatIA.objects.filter(type=ResultatIA.Type.CLASSEMENT).aggregate(m=Avg('score'))['m']
    sortie = [
        {'libelle': 'Risque de retard', 'valeur': f'{len(risques)} projet(s) sur {len(actifs)}',
         'explication': f'dont {eleves} à risque élevé ; facteurs détaillés dans « Mes étudiants » des encadrants.'},
        {'libelle': 'Candidatures à vérifier', 'valeur': str(a_verifier),
         'explication': 'CV ou lettres identiques, rafales, CV vides : voir « Candidatures à vérifier ».'},
    ]
    if pertinence is not None:
        sortie.append({'libelle': 'Pertinence moyenne des candidatures', 'valeur': f'{round(pertinence)} %',
                       'explication': 'Compatibilité CV–offre calculée par l’IA pour les candidatures reçues.'})
    return sortie

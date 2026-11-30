"""The company supervisor's side of an internship (backlog item 15).

The company supervisor of an offer follows the projects that came from it: progress,
deliverables, defense, and writes the internship evaluation at the end.
"""

from .models import ProjetPFE

S = ProjetPFE.Status

# The evaluation is written once the work is finished, and can be corrected until the defense.
ETATS_EVALUATION = (S.TERMINE, S.PLANIFIE)


def projets_du_pro(user):
    """Projects that come from one of ``user``'s offers (their interns)."""
    return ProjetPFE.objects.filter(offre__encadrant_pro=user)


def est_encadrant_pro_du(user, projet):
    return projet.offre_id is not None and projet.offre.encadrant_pro_id == user.pk


def raison_pas_d_evaluation(user, projet):
    """Why ``user`` cannot write or change the evaluation now (None when they can)."""
    if not est_encadrant_pro_du(user, projet):
        return "Seul l'encadrant de l'entreprise d'accueil évalue ce stage."
    if projet.status == S.SOUTENU:
        return 'La soutenance a eu lieu : l\'évaluation est désormais figée.'
    if projet.status not in ETATS_EVALUATION:
        return "L'évaluation s'ouvre quand l'encadrant académique a marqué le projet comme terminé."
    return None

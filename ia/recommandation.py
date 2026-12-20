"""Personalised offer recommendations for a student (item 29)."""

from offres.correspondance import correspondance

from .models import ResultatIA
from .moteur import recommandation as moteur
from .moteur.texte import normaliser
from .resultats import enregistrer
from .score import precharger


def _domaine_etudiant(profil):
    """Field of the student's « filière » (free text) among the offer fields."""
    from accounts.models import Domaine
    if profil is None or not profil.filiere:
        return None
    filiere = normaliser(profil.filiere)
    indices = {
        Domaine.GENIE_LOGICIEL: ('logiciel', 'gestion', 'web', 'developpement'),
        Domaine.DATA_IA: ('data', 'donnees', 'intelligence', ' ia', 'ia '),
        Domaine.RESEAUX: ('reseau', 'telecom'),
        Domaine.CYBERSECURITE: ('securite', 'cyber'),
        Domaine.SYSTEMES_EMBARQUES: ('embarque', 'iot', 'electronique'),
    }
    for domaine, mots in indices.items():
        if any(m.strip() in filiere for m in mots):
            return domaine
    return None


def recommander(etudiant, n=3, journaliser=True):
    """Up to ``n`` open offers the student has not applied to, best first.

    Each offer gets ``recommandation`` (score_final, raisons, confiance...).
    """
    from offres.models import Offre
    profil = getattr(etudiant, 'profil_etudiant', None)
    competences = profil.competences_list if profil else []
    deja = set(etudiant.candidatures.values_list('offre_id', flat=True))
    offres = [o for o in Offre.objects.filter(status=Offre.Status.PUBLIEE).exclude(pk__in=deja)
              .select_related('entreprise', 'encadrant_pro') if not o.candidatures_closes]
    precharger(etudiant, offres)
    domaine = _domaine_etudiant(profil)
    candidats = []
    for o in offres:
        o.match = correspondance(o.liste_competences, competences, o, etudiant)
        candidats.append({
            'offre': o, 'titre': o.titre, 'score': o.match['score'], 'meme_domaine': bool(domaine) and o.domaine == domaine,
            'nouvelle': o.est_nouvelle, 'jours_restants': o.jours_restants,
            'justification': o.match.get('justification', []), 'confiance': o.match.get('confiance', 0),
            'modele': o.match.get('backend', 'regles'), 'version': o.match.get('version', ''),
        })
    choisies = []
    for c in moteur.classer(candidats, n):
        o = c['offre']
        from offres.correspondance import niveau
        o.match_niveau = niveau(o.match['score'])
        o.recommandation = c
        choisies.append(o)
        if journaliser:
            enregistrer(ResultatIA.Type.RECOMMANDATION, 'ETUDIANT', etudiant.pk, c['score_final'],
                        c['confiance'], c['raisons'], c['modele'], c['version'], 'OFFRE', o.pk,
                        {'score_compatibilite': c['score']})
    return choisies

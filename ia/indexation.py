"""Turn platform objects into texts, skills and vectors (item 25).

Only the text needed for matching is sent to the engine: offer content, CV
text and the cover letter, and the student's profile skills/field. Names,
e-mails and phone numbers are masked by the engine before encoding.
"""

import hashlib
import logging

from .models import Vecteur
from .moteur import competences as moteur_competences
from .moteur import documents, vecteurs

logger = logging.getLogger(__name__)
MAX_CARACTERES = 20000


def lire_fichier(champ):
    """Text of an uploaded file field ('' when missing or unreadable)."""
    if not champ:
        return ''
    try:
        champ.open('rb')
        try:
            contenu = champ.read()
        finally:
            champ.close()
    except Exception:
        logger.warning('Fichier illisible pour l’IA : %s', getattr(champ, 'name', ''))
        return ''
    return documents.extraire_texte(contenu, champ.name)


def competences_plateforme():
    """Every skill listed on offers: extra vocabulary for the extractor."""
    from offres.models import Offre
    vues = set()
    for texte in Offre.objects.exclude(competences='').values_list('competences', flat=True):
        vues.update(c.strip() for c in texte.split(',') if c.strip())
    return sorted(vues)


def texte_offre(offre):
    parties = [offre.titre, offre.description, offre.competences, getattr(offre, 'missions', ''),
               getattr(offre, 'profil_recherche', ''), offre.get_domaine_display() if offre.domaine else '']
    return '\n'.join(p for p in parties if p)


def texte_candidature(candidature):
    return '\n'.join(p for p in (lire_fichier(candidature.cv), candidature.lettre_motivation) if p)


def texte_etudiant(user):
    profil = getattr(user, 'profil_etudiant', None)
    parties = []
    if profil is not None:
        parties += [profil.competences, profil.filiere, profil.bio, lire_fichier(profil.cv_base)]
    derniere = user.candidatures.order_by('-date_candidature').first() if hasattr(user, 'candidatures') else None
    if derniere is not None:
        parties.append(lire_fichier(derniere.cv))
    return '\n'.join(p for p in parties if p)


def _indexer(cible_type, cible_id, texte, competences_declarees=()):
    texte = (texte or '')[:MAX_CARACTERES]
    empreinte = hashlib.sha256(texte.encode('utf-8')).hexdigest()
    backend = vecteurs.backend_actif()
    existant = Vecteur.objects.filter(cible_type=cible_type, cible_id=cible_id).first()
    if existant and existant.empreinte == empreinte and existant.backend == backend.nom:
        return existant
    trouvees = moteur_competences.extraire(texte, supplementaires=competences_plateforme())
    noms = [nom for nom, _ in trouvees]
    for declaree in competences_declarees:
        canon = moteur_competences.canonique(declaree)
        if canon not in noms:
            trouvees.append((canon, 1))
            noms.append(canon)
    nom, version, (vecteur,) = vecteurs.encoder([texte])
    obj, _ = Vecteur.objects.update_or_create(
        cible_type=cible_type, cible_id=cible_id,
        defaults={'backend': nom, 'backend_version': version, 'vecteur': vecteur,
                  'competences': [[n, c] for n, c in trouvees], 'nb_caracteres': len(texte),
                  'empreinte': empreinte})
    return obj


def indexer_offre(offre):
    return _indexer(Vecteur.Cible.OFFRE, offre.pk, texte_offre(offre), offre.liste_competences)


def indexer_candidature(candidature):
    return _indexer(Vecteur.Cible.CANDIDATURE, candidature.pk, texte_candidature(candidature))


def indexer_etudiant(user):
    profil = getattr(user, 'profil_etudiant', None)
    declarees = profil.competences_list if profil is not None else []
    return _indexer(Vecteur.Cible.ETUDIANT, user.pk, texte_etudiant(user), declarees)


def vecteur_de(cible_type, cible_id):
    return Vecteur.objects.filter(cible_type=cible_type, cible_id=cible_id).first()


def competences_cv(user):
    """Skills found in the student's CVs that are not yet in their profile."""
    v = vecteur_de(Vecteur.Cible.ETUDIANT, user.pk)
    if v is None:
        return []
    profil = getattr(user, 'profil_etudiant', None)
    declarees = {moteur_competences.canonique(c).lower() for c in (profil.competences_list if profil else [])}
    return [n for n in v.noms_competences if n.lower() not in declarees]


def indexer_tout():
    """Index every offer, application and student (command ``ia_indexer``)."""
    from accounts.models import User
    from candidatures.models import Candidature
    from offres.models import Offre
    n = {'offres': 0, 'candidatures': 0, 'etudiants': 0}
    for offre in Offre.objects.all():
        indexer_offre(offre)
        n['offres'] += 1
    for c in Candidature.objects.all():
        indexer_candidature(c)
        n['candidatures'] += 1
    for user in User.objects.filter(role=User.Role.ETUDIANT).select_related('profil_etudiant'):
        indexer_etudiant(user)
        n['etudiants'] += 1
    return n

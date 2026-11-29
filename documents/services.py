"""Generation of official documents (backlog item 17).

- **Convention de stage**: for a project that comes from a company offer.
- **Attestation de stage**: once the project is defended (« Soutenu »).
- **Procès-verbal de soutenance**: once the project is defended, with every grade.

The data shown in a document is copied into ``Document.donnees`` when it is
generated (display-ready strings), so the document stays exactly as issued.
Generating again keeps the reference and increases the version.
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from pfe.models import ProjetPFE

from .models import Document

T = Document.Type
ETABLISSEMENT = "Tek-Up — École supérieure privée d'ingénierie et de technologies"


def nom(user):
    if user is None:
        return ''
    return user.get_full_name() or user.username


def mention(moyenne):
    if moyenne is None:
        return ''
    if moyenne >= 16:
        return 'Très bien'
    if moyenne >= 14:
        return 'Bien'
    if moyenne >= 12:
        return 'Assez bien'
    if moyenne >= 10:
        return 'Passable'
    return 'Ajourné'


def _soutenance(projet):
    # A missing reverse one-to-one raises RelatedObjectDoesNotExist, an AttributeError.
    return getattr(projet, 'soutenance', None)


def raison_impossible(projet, type_):
    """Why ``type_`` can't be generated for ``projet`` yet (None when it can)."""
    if type_ == T.CONVENTION:
        if projet.offre_id is None:
            return "Projet sans offre d'entreprise : pas de convention de stage."
        if projet.offre.entreprise_id is None:
            return ("L'offre n'indique pas d'entreprise d'accueil : l'encadrant professionnel "
                    "doit la préciser dans l'offre ou dans son profil.")
        return None
    if projet.status != ProjetPFE.Status.SOUTENU:
        return "Disponible quand le projet est « Soutenu »."
    soutenance = _soutenance(projet)
    if soutenance is None or soutenance.moyenne is None:
        return "La soutenance n'est pas encore notée."
    return None


def _commun(projet):
    etudiant = projet.etudiant
    profil = getattr(etudiant, 'profil_etudiant', None)
    return {
        'etablissement': ETABLISSEMENT,
        'etudiant': nom(etudiant),
        'etudiant_email': etudiant.email,
        'filiere': getattr(profil, 'filiere', '') or '',
        'niveau': getattr(profil, 'niveau', '') or '',
        'sujet': projet.sujet,
        'description': projet.description,
        'domaine': projet.get_domaine_display() if projet.domaine else '',
        'encadrant_acad': nom(projet.encadrant_acad) or 'À désigner',
    }


def _entreprise(projet):
    offre = projet.offre
    if offre is None:
        return {}
    pro = offre.encadrant_pro
    profil = getattr(pro, 'profil_encadrant_pro', None)
    entreprise = offre.entreprise
    return {
        'entreprise': entreprise.nom if entreprise else '',
        'entreprise_ville': entreprise.ville if entreprise else '',
        'entreprise_secteur': entreprise.secteur if entreprise else '',
        'entreprise_adresse': entreprise.localisation if entreprise else '',
        'encadrant_pro': nom(pro),
        'encadrant_pro_poste': getattr(profil, 'poste', '') or '',
        'encadrant_pro_email': pro.email,
        'offre_titre': offre.titre,
        'type_stage': offre.get_type_display(),
        'duree': offre.duree,
    }


def _resultats(projet):
    soutenance = _soutenance(projet)
    debut = timezone.localtime(soutenance.creneau.debut)
    fin = timezone.localtime(soutenance.creneau.fin)
    moyenne = float(soutenance.moyenne)
    notes = {n.jury_member_id: n for n in soutenance.notes.all()}
    return {
        'date_soutenance': f"{debut:%d/%m/%Y}",
        'horaire': f"{debut:%H:%M}–{fin:%H:%M}",
        'salle': str(soutenance.salle),
        'jury': [
            {'nom': nom(m),
             'note': f"{notes[m.pk].note:.2f}" if m.pk in notes else '—',
             'remarque': notes[m.pk].remarque if m.pk in notes else ''}
            for m in soutenance.jury.all()
        ],
        'moyenne': f"{moyenne:.2f}",
        'mention': mention(moyenne),
        'decision': 'Admis(e)' if moyenne >= 10 else 'Ajourné(e)',
    }


def donnees(projet, type_):
    data = _commun(projet)
    data.update(_entreprise(projet))
    if type_ in (T.ATTESTATION, T.PV):
        data.update(_resultats(projet))
    data['date_document'] = f"{timezone.localdate():%d/%m/%Y}"
    return data


def _nouvelle_reference(type_):
    annee = timezone.localdate().year
    prefixe = f"{Document.PREFIXES[type_]}-{annee}-"
    numero = Document.objects.filter(reference__startswith=prefixe).count() + 1
    return f"{prefixe}{numero:04d}"


class GenerationImpossible(Exception):
    pass


def generer(projet, type_, auteur):
    """Create the document, or regenerate it (same reference, next version)."""
    erreur = raison_impossible(projet, type_)
    if erreur:
        raise GenerationImpossible(erreur)
    contenu = donnees(projet, type_)
    # A (re)generated agreement waits for the company's approval (item 18).
    validation = Document.Validation.A_VALIDER if type_ == T.CONVENTION else ''
    existant = Document.objects.filter(projet=projet, type=type_).first()
    if existant is not None:
        if existant.est_verrouille:
            raise GenerationImpossible(
                "Convention validée par l'entreprise : elle ne peut plus être régénérée.")
        existant.donnees = contenu
        existant.version += 1
        existant.genere_par = auteur
        existant.validation = validation
        existant.save()
        return existant, False
    for _ in range(5):
        try:
            with transaction.atomic():
                return Document.objects.create(
                    projet=projet, type=type_, reference=_nouvelle_reference(type_),
                    donnees=contenu, genere_par=auteur, validation=validation,
                ), True
        except IntegrityError:
            continue  # reference taken by a simultaneous generation: take the next number
    raise GenerationImpossible("Référence indisponible, réessayez.")


def peut_voir(user, document):
    """Admin, the student and the academic supervisor see all documents of the project;
    the company supervisor sees the agreement; the jury sees the minutes."""
    projet = document.projet
    if user.is_admin_role or user.pk in (projet.etudiant_id, projet.encadrant_acad_id):
        return True
    if document.type == T.CONVENTION and projet.offre_id and user.pk == projet.offre.encadrant_pro_id:
        return True
    if document.type == T.PV and user.is_jury:
        soutenance = _soutenance(projet)
        return soutenance is not None and soutenance.jury.filter(pk=user.pk).exists()
    return False


# ---------------------------------------------------------------------------
# Company approval of the agreement (item 18)
# ---------------------------------------------------------------------------

def peut_valider(user, document):
    """The company supervisor of the offer can decide while the agreement waits."""
    projet = document.projet
    return (
        document.type == T.CONVENTION
        and document.validation == Document.Validation.A_VALIDER
        and user.is_encadrant_pro
        and projet.offre_id is not None
        and projet.offre.encadrant_pro_id == user.pk
    )


def valider(document, user):
    """Approve the agreement: conditional update so two clicks can't both apply."""
    maintenant = timezone.now()
    fait = Document.objects.filter(pk=document.pk, validation=Document.Validation.A_VALIDER).update(
        validation=Document.Validation.VALIDEE, valide_par=user, valide_le=maintenant,
        commentaire_entreprise='',
    )
    document.refresh_from_db()
    return bool(fait)


def demander_modification(document, user, commentaire):
    fait = Document.objects.filter(pk=document.pk, validation=Document.Validation.A_VALIDER).update(
        validation=Document.Validation.A_MODIFIER, commentaire_entreprise=commentaire,
        valide_par=None, valide_le=None,
    )
    document.refresh_from_db()
    return bool(fait)

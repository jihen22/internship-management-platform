from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from accounts.models import Domaine
from offres.models import Offre


class ProjetPFE(models.Model):
    """Projet de Fin d'Études (PFE) associated with a student and supervisors."""

    class Status(models.TextChoices):
        """Lifecycle states. Allowed moves between them live in ``pfe/workflow.py``."""

        EN_ATTENTE = 'EN_ATTENTE', "En attente d'encadrant"
        EN_COURS = 'EN_COURS', 'En cours'
        TERMINE = 'TERMINE', 'Terminé'
        PLANIFIE = 'PLANIFIE', 'Soutenance planifiée'
        SOUTENU = 'SOUTENU', 'Soutenu'

    etudiant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='projets_pfe',
        limit_choices_to={'role': 'ETUDIANT'},
        verbose_name='Étudiant',
    )
    encadrant_acad = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='projets_encadres_acad',
        limit_choices_to={'role': 'ENCADRANT_ACAD'},
        verbose_name='Encadrant académique',
    )
    offre = models.ForeignKey(
        Offre,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='projets_pfe',
        verbose_name='Offre',
    )
    sujet = models.CharField('Sujet', max_length=300)
    domaine = models.CharField(
        'Domaine',
        max_length=30,
        choices=Domaine.choices,
        blank=True,
        help_text="Sert à proposer un encadrant académique de ce domaine.",
    )
    description = models.TextField('Description', blank=True)
    status = models.CharField(
        'Statut',
        max_length=20,
        choices=Status.choices,
        default=Status.EN_ATTENTE,
    )
    date_creation = models.DateTimeField('Date de création', auto_now_add=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'projet PFE'
        verbose_name_plural = 'projets PFE'

    def __str__(self):
        return self.sujet

    def save(self, *args, **kwargs):
        """Pick the initial state on creation and record it in the history.

        A new project starts "en attente", or directly "en cours" when it is created
        with its academic supervisor. Later changes go through ``pfe.workflow``.
        """
        adding = self._state.adding
        if adding and self.encadrant_acad_id and self.status == self.Status.EN_ATTENTE:
            self.status = self.Status.EN_COURS
        super().save(*args, **kwargs)
        if adding:
            HistoriqueStatut.objects.create(projet=self, ancien='', nouveau=self.status)

    @property
    def etapes(self):
        """Main path of the lifecycle with a flag for done / current steps (for the stepper)."""
        ordre = [self.Status.EN_ATTENTE, self.Status.EN_COURS, self.Status.TERMINE,
                 self.Status.PLANIFIE, self.Status.SOUTENU]
        index = ordre.index(self.status)
        return [
            {'code': code, 'label': code.label, 'fait': i < index, 'courant': i == index}
            for i, code in enumerate(ordre)
        ]


class HistoriqueStatut(models.Model):
    """One line per status change of a PFE project (who, when, from what to what)."""

    projet = models.ForeignKey(
        ProjetPFE,
        on_delete=models.CASCADE,
        related_name='historique',
        verbose_name='Projet PFE',
    )
    ancien = models.CharField('Ancien statut', max_length=20, choices=ProjetPFE.Status.choices, blank=True)
    nouveau = models.CharField('Nouveau statut', max_length=20, choices=ProjetPFE.Status.choices)
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
        verbose_name='Auteur',
    )
    date = models.DateTimeField('Date', auto_now_add=True)

    class Meta:
        ordering = ['date', 'pk']
        verbose_name = 'changement de statut'
        verbose_name_plural = 'historique des statuts'

    def __str__(self):
        return f'{self.projet} : {self.ancien or "—"} → {self.nouveau}'


class LivrableQuerySet(models.QuerySet):
    def dernieres_versions(self):
        """Only the latest version of each deliverable (the ones with no newer version)."""
        return self.filter(version_suivante__isnull=True)


class Livrable(models.Model):
    """One version of a deliverable submitted by a student for their PFE.

    Uploading a new version creates a new ``Livrable`` linked to the previous one
    through ``version_precedente`` (item 12), so the whole history is kept.
    """

    class Status(models.TextChoices):
        DEPOSE = 'DEPOSE', 'Déposé'
        VALIDE = 'VALIDE', 'Validé'
        A_CORRIGER = 'A_CORRIGER', 'À corriger'
        REMPLACE = 'REMPLACE', 'Remplacé avant relecture'

    projet = models.ForeignKey(
        ProjetPFE,
        on_delete=models.CASCADE,
        related_name='livrables',
        verbose_name='Projet PFE',
    )
    titre = models.CharField('Titre', max_length=200)
    fichier = models.FileField('Fichier', upload_to='livrables/%Y/%m/')
    commentaire = models.TextField('Commentaire', blank=True)
    status = models.CharField(
        'Statut',
        max_length=20,
        choices=Status.choices,
        default=Status.DEPOSE,
    )
    commentaire_encadrant = models.TextField("Commentaire de l'encadrant", blank=True)
    date_depot = models.DateTimeField('Date de dépôt', auto_now_add=True)
    version = models.PositiveSmallIntegerField('Version', default=1)
    version_precedente = models.OneToOneField(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='version_suivante',
        verbose_name='Version précédente',
    )

    objects = LivrableQuerySet.as_manager()

    class Meta:
        ordering = ['-date_depot']
        verbose_name = 'livrable'
        verbose_name_plural = 'livrables'

    def __str__(self):
        return f'{self.titre} (v{self.version})'

    @property
    def est_derniere_version(self):
        try:
            self.version_suivante
        except Livrable.DoesNotExist:
            return True
        return False


def regrouper_versions(livrables):
    """Group versions by deliverable without extra queries.

    Returns a list of ``(latest_version, [older versions, newest first])``,
    newest deliverables first.
    """
    livrables = list(livrables)
    par_id = {lv.pk: lv for lv in livrables}
    ont_suivante = {lv.version_precedente_id for lv in livrables if lv.version_precedente_id}
    groupes = []
    for lv in livrables:
        if lv.pk in ont_suivante:
            continue
        anciennes = []
        precedente = par_id.get(lv.version_precedente_id)
        while precedente is not None:
            anciennes.append(precedente)
            precedente = par_id.get(precedente.version_precedente_id)
        groupes.append((lv, anciennes))
    # Newest first; the id breaks ties between uploads in the same instant.
    groupes.sort(key=lambda g: (g[0].date_depot, g[0].pk), reverse=True)
    return groupes


def valider_taille_piece_jointe(fichier):
    if fichier.size > MessageSuivi.TAILLE_MAX:
        raise ValidationError('La pièce jointe ne doit pas dépasser 10 Mo.')


class MessageSuivi(models.Model):
    """A message in the follow-up space of a PFE project (item 11).

    The conversation is between the student and their academic supervisor.
    """

    TAILLE_MAX = 10 * 1024 * 1024

    projet = models.ForeignKey(
        ProjetPFE,
        on_delete=models.CASCADE,
        related_name='messages_suivi',
        verbose_name='Projet PFE',
    )
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='messages_suivi',
        verbose_name='Auteur',
    )
    contenu = models.TextField('Message')
    piece_jointe = models.FileField(
        'Pièce jointe', upload_to='suivi/%Y/%m/', blank=True,
        validators=[valider_taille_piece_jointe],
    )
    date = models.DateTimeField('Envoyé le', auto_now_add=True)

    class Meta:
        ordering = ['date', 'pk']
        verbose_name = 'message de suivi'
        verbose_name_plural = 'messages de suivi'

    def __str__(self):
        return f'{self.auteur} → {self.projet} : {self.contenu[:40]}'

    @property
    def nom_piece_jointe(self):
        return self.piece_jointe.name.rsplit('/', 1)[-1] if self.piece_jointe else ''


class LectureSuivi(models.Model):
    """When a participant last read a project's follow-up space (for unread counts)."""

    projet = models.ForeignKey(ProjetPFE, on_delete=models.CASCADE, related_name='lectures_suivi')
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    derniere_lecture = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['projet', 'utilisateur'], name='lecture_suivi_unique'),
        ]
        verbose_name = 'lecture du suivi'
        verbose_name_plural = 'lectures du suivi'


class EvaluationStage(models.Model):
    """The company supervisor's evaluation of the internship (backlog item 15).

    One per project, written by the supervisor of the offer the project comes from,
    once the work is finished (« Terminé » or later). It stays editable until the
    defense has taken place (« Soutenu »), then it is part of the record.
    """

    NOTE_CRITERE = [MinValueValidator(1), MaxValueValidator(5)]
    CRITERES = (
        ('competences_techniques', 'Compétences techniques'),
        ('autonomie', 'Autonomie et initiative'),
        ('communication', 'Communication'),
        ('integration', "Intégration dans l'équipe"),
        ('qualite_travail', 'Qualité du travail rendu'),
    )

    projet = models.OneToOneField(ProjetPFE, on_delete=models.CASCADE, related_name='evaluation_stage')
    evaluateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+',
        verbose_name='Évalué par',
    )
    competences_techniques = models.PositiveSmallIntegerField('Compétences techniques', validators=NOTE_CRITERE)
    autonomie = models.PositiveSmallIntegerField('Autonomie et initiative', validators=NOTE_CRITERE)
    communication = models.PositiveSmallIntegerField('Communication', validators=NOTE_CRITERE)
    integration = models.PositiveSmallIntegerField("Intégration dans l'équipe", validators=NOTE_CRITERE)
    qualite_travail = models.PositiveSmallIntegerField('Qualité du travail rendu', validators=NOTE_CRITERE)
    note = models.DecimalField(
        'Note proposée (/20)', max_digits=4, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        help_text="Votre proposition de note pour le stage ; le jury reste seul à fixer la note de soutenance.",
    )
    points_forts = models.TextField('Points forts', blank=True)
    axes_amelioration = models.TextField("Axes d'amélioration", blank=True)
    recommande = models.BooleanField("Je recommanderais ce stagiaire", default=True)
    date = models.DateTimeField('Évalué le', auto_now=True)

    class Meta:
        verbose_name = 'évaluation de stage'
        verbose_name_plural = 'évaluations de stage'

    def __str__(self):
        return f'Évaluation de stage — {self.projet}'

    def criteres(self):
        """[(label, score /5)] in display order."""
        return [(label, getattr(self, champ)) for champ, label in self.CRITERES]

    @property
    def moyenne_criteres(self):
        notes = [getattr(self, champ) for champ, _ in self.CRITERES]
        return round(sum(notes) / len(notes), 1)

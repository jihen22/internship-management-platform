from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from accounts.models import Domaine, Entreprise, ProfilEtudiant


class Offre(models.Model):
    """A job/internship offer published by a company supervisor."""

    class Status(models.TextChoices):
        BROUILLON = 'BROUILLON', 'Brouillon'
        EN_VALIDATION = 'EN_VALIDATION', 'En attente de validation'
        PUBLIEE = 'PUBLIEE', 'Publiée'
        REFUSEE = 'REFUSEE', 'Refusée'

    class Type(models.TextChoices):
        STAGE = 'STAGE', 'Stage'
        PFE = 'PFE', 'PFE'

    class Modalite(models.TextChoices):
        PRESENTIEL = 'PRESENTIEL', 'Sur site'
        HYBRIDE = 'HYBRIDE', 'Hybride'
        DISTANCIEL = 'DISTANCIEL', 'À distance'

    encadrant_pro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='offres',
        verbose_name='Encadrant professionnel',
    )
    entreprise = models.ForeignKey(
        Entreprise, on_delete=models.PROTECT, null=True, blank=True,
        related_name='offres', verbose_name="Entreprise d'accueil",
    )
    titre = models.CharField('Titre', max_length=200)
    description = models.TextField('Description', help_text='Le contexte du projet et ses objectifs.')
    missions = models.TextField(
        'Missions principales', blank=True,
        help_text='Une mission par ligne : elles s\'affichent en liste sur l\'offre.')
    competences = models.CharField('Compétences requises', max_length=255, blank=True)
    profil_recherche = models.TextField('Profil recherché', blank=True)
    niveau_requis = models.CharField('Niveau requis', max_length=100, blank=True,
                                     choices=ProfilEtudiant.Niveau.choices)
    duree = models.CharField('Durée', max_length=100, blank=True, help_text='Ex : 6 mois')
    date_debut = models.DateField('Date de début souhaitée', null=True, blank=True)
    nombre_postes = models.PositiveSmallIntegerField('Nombre de stagiaires', default=1)
    modalite = models.CharField('Modalité', max_length=20, choices=Modalite.choices,
                                default=Modalite.PRESENTIEL)
    lieu = models.CharField('Lieu', max_length=120, blank=True,
                            help_text="Par défaut, la ville de l'entreprise.")
    gratification = models.PositiveIntegerField(
        'Gratification mensuelle (DT)', null=True, blank=True,
        help_text='Laissez vide si le stage n\'est pas rémunéré.')
    date_limite = models.DateField('Date limite de candidature', null=True, blank=True)
    domaine = models.CharField(
        'Domaine',
        max_length=30,
        choices=Domaine.choices,
        blank=True,
        help_text="L'offre est validée par un encadrant académique de ce domaine.",
    )
    type = models.CharField('Type', max_length=20, choices=Type.choices, default=Type.STAGE)
    status = models.CharField('Statut', max_length=20, choices=Status.choices, default=Status.BROUILLON)
    motif_refus = models.TextField('Motif du refus', blank=True)
    date_creation = models.DateTimeField('Date de création', auto_now_add=True)
    date_publication = models.DateTimeField('Date de publication', null=True, blank=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'offre'
        verbose_name_plural = 'offres'

    def __str__(self):
        return self.titre

    def get_absolute_url(self):
        return reverse('offres:offre_detail', args=[self.pk])

    @property
    def is_editable(self):
        """Draft and rejected offers can still be edited by their owner."""
        return self.status in (self.Status.BROUILLON, self.Status.REFUSEE)

    @property
    def liste_missions(self):
        return [ligne.strip(' -•*\t') for ligne in self.missions.splitlines() if ligne.strip(' -•*\t')]

    @property
    def liste_competences(self):
        return [c.strip() for c in self.competences.split(',') if c.strip()]

    @property
    def lieu_affiche(self):
        return self.lieu or getattr(self.entreprise, 'ville', '')

    @property
    def image_couverture(self):
        """Static path of the cover photo: one per field (see offres/static/img/offres/CREDITS.md)."""
        return f"img/offres/{(self.domaine or 'generique').lower()}.jpg"

    @property
    def jours_restants(self):
        """Days left to apply (0 on the last day), or None without a deadline."""
        if self.date_limite is None:
            return None
        return (self.date_limite - timezone.localdate()).days

    @property
    def urgence(self):
        """'danger' in the last week, 'warning' in the last two weeks, else ''."""
        jours = self.jours_restants
        if jours is None or jours < 0:
            return ''
        return 'danger' if jours <= 7 else 'warning' if jours <= 14 else ''

    @property
    def est_nouvelle(self):
        """Published during the last 7 days."""
        return (self.date_publication is not None
                and timezone.now() - self.date_publication <= timedelta(days=7))

    @property
    def candidatures_closes(self):
        """True once the application deadline has passed."""
        return self.date_limite is not None and self.date_limite < timezone.localdate()

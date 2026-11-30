"""Log of critical actions (backlog item 23).

One row per sensitive action: who did it (and their role at that moment), what, on
which object, when and from which IP address. Rows are only ever added: the admin
pages are read-only and nothing in the application edits or deletes them.
"""

from django.conf import settings
from django.db import models


class Action(models.TextChoices):
    # Security
    CONNEXION = 'CONNEXION', 'Connexion'
    CONNEXION_ECHOUEE = 'CONNEXION_ECHOUEE', 'Connexion échouée'
    DECONNEXION = 'DECONNEXION', 'Déconnexion'
    MOT_DE_PASSE = 'MOT_DE_PASSE', 'Mot de passe modifié'
    COMPTE_MODIFIE = 'COMPTE_MODIFIE', 'Rôle ou droits modifiés'
    # Offers and applications
    OFFRE_VALIDEE = 'OFFRE_VALIDEE', 'Offre validée'
    OFFRE_REFUSEE = 'OFFRE_REFUSEE', 'Offre refusée'
    CANDIDATURE_ACCEPTEE = 'CANDIDATURE_ACCEPTEE', 'Candidature acceptée'
    CANDIDATURE_REFUSEE = 'CANDIDATURE_REFUSEE', 'Candidature refusée'
    # PFE projects
    STATUT_PROJET = 'STATUT_PROJET', 'Statut de projet modifié'
    LIVRABLE_VALIDE = 'LIVRABLE_VALIDE', 'Livrable validé'
    LIVRABLE_A_CORRIGER = 'LIVRABLE_A_CORRIGER', 'Corrections demandées'
    EVALUATION_STAGE = 'EVALUATION_STAGE', 'Évaluation de stage'
    # Defenses
    SOUTENANCE_PLANIFIEE = 'SOUTENANCE_PLANIFIEE', 'Soutenance planifiée'
    SOUTENANCE_MODIFIEE = 'SOUTENANCE_MODIFIEE', 'Soutenance modifiée'
    NOTE_SAISIE = 'NOTE_SAISIE', 'Note de soutenance saisie'
    # Documents
    DOCUMENT_GENERE = 'DOCUMENT_GENERE', 'Document généré'
    CONVENTION_VALIDEE = 'CONVENTION_VALIDEE', 'Convention validée'
    CONVENTION_A_MODIFIER = 'CONVENTION_A_MODIFIER', 'Modification de convention demandée'


CATEGORIES = {
    'securite': ('Sécurité', [Action.CONNEXION, Action.CONNEXION_ECHOUEE, Action.DECONNEXION,
                              Action.MOT_DE_PASSE, Action.COMPTE_MODIFIE]),
    'offres': ('Offres et candidatures', [Action.OFFRE_VALIDEE, Action.OFFRE_REFUSEE,
                                          Action.CANDIDATURE_ACCEPTEE, Action.CANDIDATURE_REFUSEE]),
    'projets': ('Projets PFE', [Action.STATUT_PROJET, Action.LIVRABLE_VALIDE, Action.LIVRABLE_A_CORRIGER,
                                Action.EVALUATION_STAGE]),
    'soutenances': ('Soutenances', [Action.SOUTENANCE_PLANIFIEE, Action.SOUTENANCE_MODIFIEE, Action.NOTE_SAISIE]),
    'documents': ('Documents', [Action.DOCUMENT_GENERE, Action.CONVENTION_VALIDEE, Action.CONVENTION_A_MODIFIER]),
}

# Actions shown in red: possible security incidents.
SENSIBLES = {Action.CONNEXION_ECHOUEE, Action.COMPTE_MODIFIE}


def categorie_de(action):
    return next((cle for cle, (_, actions) in CATEGORIES.items() if action in actions), '')


class EntreeJournal(models.Model):
    date = models.DateTimeField('Date', auto_now_add=True, db_index=True)
    acteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name='Utilisateur',
    )
    # Copied at the time of the action: the account may later be renamed, change role or be deleted.
    acteur_nom = models.CharField('Nom', max_length=150, blank=True)
    acteur_role = models.CharField('Rôle', max_length=30, blank=True)
    action = models.CharField('Action', max_length=30, choices=Action.choices, db_index=True)
    objet_type = models.CharField("Type d'objet", max_length=60, blank=True)
    objet_id = models.PositiveIntegerField('Identifiant', null=True, blank=True)
    description = models.CharField('Description', max_length=300)
    adresse_ip = models.GenericIPAddressField('Adresse IP', null=True, blank=True)
    details = models.JSONField('Détails', default=dict, blank=True)

    class Meta:
        ordering = ['-date', '-pk']
        verbose_name = 'entrée du journal'
        verbose_name_plural = 'journal des actions'

    def __str__(self):
        return f'{self.date:%d/%m/%Y %H:%M} — {self.acteur_nom or "anonyme"} — {self.get_action_display()}'

    @property
    def categorie(self):
        return categorie_de(self.action)

    @property
    def role_libelle(self):
        from accounts.models import User
        return dict(User.Role.choices).get(self.acteur_role, self.acteur_role)

    @property
    def sensible(self):
        return self.action in SENSIBLES

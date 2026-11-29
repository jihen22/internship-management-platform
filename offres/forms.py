from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin, EntrepriseForm
from accounts.models import Entreprise

from .models import Offre


class OffreForm(BootstrapFormMixin, forms.ModelForm):
    """The offer wizard: host company, the position, the profile wanted, the conditions.

    The host company is either the supervisor's own company, another company already
    on the platform, or a new one created on the fly (``EntrepriseForm``, prefix ``ent``).
    """

    MIENNE, EXISTANTE, NOUVELLE = 'mienne', 'existante', 'nouvelle'

    choix_entreprise = forms.ChoiceField(
        label="Entreprise d'accueil",
        choices=[(MIENNE, 'Mon entreprise'), (EXISTANTE, 'Une entreprise déjà inscrite'),
                 (NOUVELLE, 'Une nouvelle entreprise')],
        widget=forms.RadioSelect,
    )
    entreprise_existante = forms.ModelChoiceField(
        label='Entreprise', queryset=Entreprise.objects.all(), required=False,
        empty_label='-- Choisir une entreprise --',
    )

    class Meta:
        model = Offre
        fields = ('titre', 'type', 'domaine', 'description', 'missions',
                  'competences', 'niveau_requis', 'profil_recherche',
                  'duree', 'date_debut', 'nombre_postes', 'modalite', 'lieu', 'gratification', 'date_limite')
        widgets = {
            'titre': forms.TextInput(attrs={'placeholder': 'Ex. : Développement d\'une plateforme de suivi des livraisons'}),
            'type': forms.RadioSelect,
            'modalite': forms.RadioSelect,
            'description': forms.Textarea(attrs={
                'rows': 5, 'placeholder': 'Le contexte, le problème à résoudre, ce que le stagiaire va construire…'}),
            'missions': forms.Textarea(attrs={
                'rows': 4, 'placeholder': "Analyser le besoin avec l'équipe produit\nDévelopper l'API REST\nRédiger les tests"}),
            'competences': forms.TextInput(attrs={'placeholder': 'Ex. : Python, Django, SQL'}),
            'profil_recherche': forms.Textarea(attrs={
                'rows': 3, 'placeholder': 'Autonome, curieux(se), à l\'aise en équipe…'}),
            'duree': forms.TextInput(attrs={'placeholder': 'Ex. : 6 mois'}),
            'date_debut': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'date_limite': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'nombre_postes': forms.NumberInput(attrs={'min': 1, 'max': 20}),
            'gratification': forms.NumberInput(attrs={'min': 0, 'step': 50, 'placeholder': 'Ex. : 600'}),
            'lieu': forms.TextInput(attrs={'placeholder': 'Ex. : Tunis, Les Berges du Lac'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        profil = getattr(user, 'profil_encadrant_pro', None)
        self.mon_entreprise = getattr(profil, 'entreprise', None)
        self.entreprise_form = EntrepriseForm(self.data or None, prefix='ent')
        self.entreprise_reutilisee = None

        # Blank in the database for older offers, but required for every new or edited one.
        self.fields['domaine'].required = True
        self.fields['nombre_postes'].min_value = 1
        self.fields['nombre_postes'].max_value = 20
        for name in ('date_debut', 'date_limite'):
            self.fields[name].input_formats = ['%Y-%m-%d']
        for name in ('type', 'modalite'):
            self.fields[name].widget.attrs.pop('class', None)
        self.fields['choix_entreprise'].widget.attrs.pop('class', None)

        actuelle = self.instance.entreprise if self.instance.pk else None
        if actuelle is not None and actuelle != self.mon_entreprise:
            self.initial.setdefault('choix_entreprise', self.EXISTANTE)
            self.initial.setdefault('entreprise_existante', actuelle.pk)
        else:
            self.initial.setdefault('choix_entreprise', self.MIENNE if self.mon_entreprise else self.NOUVELLE)

    def clean(self):
        cleaned = super().clean()
        choix = cleaned.get('choix_entreprise')
        if choix == self.MIENNE and self.mon_entreprise is None:
            self.add_error('choix_entreprise',
                           "Votre profil n'indique pas encore d'entreprise : choisissez-en une ou créez-la.")
        elif choix == self.EXISTANTE and not cleaned.get('entreprise_existante'):
            self.add_error('entreprise_existante', 'Choisissez une entreprise dans la liste.')
        elif choix == self.NOUVELLE:
            # A company typed again by mistake is simply reused, not refused.
            self.entreprise_reutilisee = Entreprise.trouver(self.data.get('ent-nom'))
            if self.entreprise_reutilisee is None and not self.entreprise_form.is_valid():
                self.add_error('choix_entreprise', 'Complétez la fiche de la nouvelle entreprise.')

        debut, limite = cleaned.get('date_debut'), cleaned.get('date_limite')
        if limite and 'date_limite' in self.changed_data and limite < timezone.localdate():
            self.add_error('date_limite', 'La date limite ne peut pas être déjà passée.')
        if debut and limite and limite > debut:
            self.add_error('date_limite', 'La date limite doit précéder le début du stage.')
        return cleaned

    def entreprise_choisie(self):
        """The host company the offer will be saved with (the new one is created here)."""
        choix = self.cleaned_data['choix_entreprise']
        if choix == self.MIENNE:
            return self.mon_entreprise
        if choix == self.EXISTANTE:
            return self.cleaned_data['entreprise_existante']
        if self.entreprise_reutilisee is not None:
            return self.entreprise_reutilisee
        entreprise = self.entreprise_form.save(commit=False)
        entreprise.cree_par = self.user
        entreprise.save()
        return entreprise

    def save(self, commit=True):
        self.instance.entreprise = self.entreprise_choisie()
        profil = getattr(self.user, 'profil_encadrant_pro', None)
        if profil is not None and profil.entreprise_id is None:
            # A supervisor without a company joins the first one they publish for.
            profil.entreprise = self.instance.entreprise
            profil.save(update_fields=['entreprise'])
        return super().save(commit)

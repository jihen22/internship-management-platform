from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Entreprise, ProfilEtudiant, ProfilEncadrantPro, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'email', 'role', 'domaine', 'is_staff')
    list_filter = ('role', 'domaine', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'email')

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Rôle', {'fields': ('role', 'domaine', 'capacite_encadrement')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Rôle', {'fields': ('role', 'domaine', 'capacite_encadrement')}),
    )


@admin.register(ProfilEtudiant)
class ProfilEtudiantAdmin(admin.ModelAdmin):
    list_display = ('user', 'filiere', 'niveau', 'telephone')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'filiere')


@admin.register(ProfilEncadrantPro)
class ProfilEncadrantProAdmin(admin.ModelAdmin):
    list_display = ('user', 'entreprise', 'poste', 'telephone')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'entreprise__nom')
    list_select_related = ('user', 'entreprise')


@admin.register(Entreprise)
class EntrepriseAdmin(admin.ModelAdmin):
    list_display = ('nom', 'secteur', 'ville', 'taille', 'nb_encadrants', 'nb_offres')
    list_filter = ('taille', 'ville')
    search_fields = ('nom', 'secteur', 'ville')

    def get_queryset(self, request):
        from django.db.models import Count
        return super().get_queryset(request).annotate(
            _encadrants=Count('encadrants', distinct=True), _offres=Count('offres', distinct=True))

    @admin.display(description='Encadrants', ordering='_encadrants')
    def nb_encadrants(self, obj):
        return obj._encadrants

    @admin.display(description='Offres', ordering='_offres')
    def nb_offres(self, obj):
        return obj._offres

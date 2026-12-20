from django.contrib import admin

from .models import TacheIA


@admin.register(TacheIA)
class TacheIAAdmin(admin.ModelAdmin):
    list_display = ('id', 'type', 'statut', 'tentatives', 'date_creation', 'date_fin')
    list_filter = ('type', 'statut')
    readonly_fields = [f.name for f in TacheIA._meta.fields]

from django.contrib import admin

from .models import EntreeJournal


@admin.register(EntreeJournal)
class EntreeJournalAdmin(admin.ModelAdmin):
    """Read-only: the log is evidence, nobody edits or deletes it."""

    list_display = ('date', 'acteur_nom', 'acteur_role', 'action', 'description', 'adresse_ip')
    list_filter = ('action', 'acteur_role')
    search_fields = ('acteur_nom', 'description', 'adresse_ip')
    date_hierarchy = 'date'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

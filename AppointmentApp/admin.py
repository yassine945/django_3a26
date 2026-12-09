from datetime import timedelta

from django.contrib import admin
from django.utils import timezone

from .models import Appointment, Status


class AppointmentInline(admin.StackedInline):
    """Historique des rendez-vous affiché dans la fiche du patient."""
    model = Appointment
    extra = 0
    fields = ('doctor', 'appointment_date', 'duration_minutes', 'status', 'reason', 'prescription')
    autocomplete_fields = ('doctor',)
    show_change_link = True


class DateRangeFilter(admin.SimpleListFilter):
    title = 'date du rendez-vous'
    parameter_name = 'periode'

    def lookups(self, request, model_admin):
        return (
            ('today', "Aujourd'hui"),
            ('week', 'Cette semaine'),
            ('upcoming', 'À venir'),
        )

    def queryset(self, request, queryset):
        today = timezone.localdate()
        if self.value() == 'today':
            return queryset.filter(appointment_date__date=today)
        if self.value() == 'week':
            week_start = today - timedelta(days=today.weekday())  # lundi
            week_end = week_start + timedelta(days=6)              # dimanche
            return queryset.filter(appointment_date__date__range=(week_start, week_end))
        if self.value() == 'upcoming':
            return queryset.filter(appointment_date__gt=timezone.now())
        return queryset


@admin.action(description='Confirmer les rendez-vous sélectionnés')
def confirmer_rdv(modeladmin, request, queryset):
    # update() : une seule requête SQL, sans save() ni clean()
    nb = queryset.update(status=Status.CONFIRMED)
    modeladmin.message_user(request, f'{nb} rendez-vous confirmé(s).')


@admin.action(description='Annuler les rendez-vous sélectionnés')
def annuler_rdv(modeladmin, request, queryset):
    nb = queryset.update(status=Status.CANCELLED)
    modeladmin.message_user(request, f'{nb} rendez-vous annulé(s).')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('appointment_date', 'doctor', 'patient', 'duration_minutes', 'status')
    list_filter = ('status', 'doctor', DateRangeFilter)
    search_fields = (
        'patient__last_name',
        'patient__national_id',
        'doctor__last_name',
        'doctor__license_number',
    )
    ordering = ('-appointment_date',)
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ('doctor', 'patient')
    list_per_page = 10
    date_hierarchy = 'appointment_date'
    actions = [confirmer_rdv, annuler_rdv]
    fieldsets = (
        ('Participants', {'fields': ('doctor', 'patient')}),
        ('Planification', {'fields': ('appointment_date', 'duration_minutes', 'status')}),
        ('Dossier', {'fields': ('reason', 'prescription')}),
        ('Suivi', {'fields': ('created_at', 'updated_at')}),
    )

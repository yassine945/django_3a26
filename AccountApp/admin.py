from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Sum
from django.utils import timezone

from AppointmentApp.admin import AppointmentInline
from AppointmentApp.models import Status

from .models import Doctor, Patient, Specialty, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    # Formulaire de création dédié : le mot de passe est toujours haché
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations personnelles', {'fields': ('first_name', 'last_name', 'email')}),
    )


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    ordering = ('name',)


class AccountAdminMixin:
    """Le mot de passe n'est pas saisi dans les fieldsets de Doctor / Patient :
    il se définit ensuite depuis « Utilisateurs » (ou manage.py changepassword)."""

    business_id_field = None

    def save_model(self, request, obj, form, change):
        if not change:
            obj.set_unusable_password()
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        # L'identifiant métier n'est plus modifiable après la création
        readonly = tuple(super().get_readonly_fields(request, obj))
        return readonly + (self.business_id_field,) if obj else readonly


@admin.register(Doctor)
class DoctorAdmin(AccountAdminMixin, admin.ModelAdmin):
    business_id_field = 'license_number'
    list_display = ('last_name', 'first_name', 'license_number', 'phone', 'duree_confirmee_du_jour')
    list_filter = ('specialties',)
    search_fields = ('license_number', 'last_name', 'first_name')
    ordering = ('last_name',)
    filter_horizontal = ('specialties',)
    list_per_page = 10
    fieldsets = (
        ('Compte', {'fields': ('username', 'first_name', 'last_name', 'email')}),
        ('Médecin', {'fields': ('license_number', 'phone', 'specialties')}),
    )

    @admin.display(description="RDV confirmés aujourd'hui (min)")
    def duree_confirmee_du_jour(self, obj):
        total = obj.appointments.filter(
            status=Status.CONFIRMED,
            appointment_date__date=timezone.localdate(),
        ).aggregate(total=Sum('duration_minutes'))['total']
        return total or 0


@admin.register(Patient)
class PatientAdmin(AccountAdminMixin, admin.ModelAdmin):
    business_id_field = 'national_id'
    list_display = ('last_name', 'first_name', 'national_id', 'phone', 'birth_date')
    search_fields = ('last_name', 'first_name', 'national_id')
    ordering = ('last_name',)
    list_per_page = 10
    inlines = [AppointmentInline]
    fieldsets = (
        ('Compte', {'fields': ('username', 'first_name', 'last_name', 'email')}),
        ('Patient', {'fields': ('national_id', 'phone', 'birth_date')}),
    )

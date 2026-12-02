from django.utils import timezone
from datetime import timedelta
from django.contrib import admin
from .models import Appointment


# Register your models here.
#admin.site.register(Appointment)
def confirmed_appointments(modeladmin, request, queryset):
    queryset.update(status='confirmed')



class DateAppointmentFilter(admin.SimpleListFilter):
    title = 'date du rdv'
    parameter_name = 'filter'
   
    def lookups(self, request, model_admin):
        return (
            ('today', 'Today'),
            ('this_week', 'This Week'),
            ('this_month', 'This Month'),
        )

    def queryset(self, request, queryset):
        today = timezone.now()
        if self.value() == 'today':
            return queryset.filter(appointment_date__date=today.date())
        if self.value() == 'upcoming':
            return queryset.filter(appointment_date__date__gt=today.date())
        if self.value() == 'this_week':
            start=today - timedelta(days=today.weekday())
            end=start + timedelta(days=6)
            return queryset.filter(appointment_date__date__range=(start.date(), end.date()))
        return queryset


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('reason', 'status','duration_minutes', 'appointment_date')
    list_filter = ('status', 'appointment_date' , DateAppointmentFilter)
    list_editable = ('status', 'duration_minutes')
    search_fields = ('reason', 'status', 'appointment_date')
    actions = [confirmed_appointments]
    ordering = ('appointment_date',)
    list_per_page = 2
    fieldsets = (
        ('Description', {
            'fields': ('reason', 'status', 'prescription')
        }),
        ("date + duration", {
            'fields': ('appointment_date', 'duration_minutes')
        }),
        ("patient/doctor", {
            'fields': ('patient', 'doctor')
        }),
        ("planification", {
            'fields': ('created_at', 'updated_at')
        }),


    )
    readonly_fields = ('created_at', 'updated_at')

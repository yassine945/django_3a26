from django import forms

from .models import Appointment


class DateTimeLocalInput(forms.DateTimeInput):
    """Sélecteur date + heure natif du navigateur (<input type="datetime-local">)."""
    input_type = 'datetime-local'

    def __init__(self, attrs=None, format='%Y-%m-%dT%H:%M'):
        super().__init__(attrs=attrs, format=format)


class AppointmentForm(forms.ModelForm):
    """Formulaire de prise de rendez-vous : le patient et le statut ne sont pas saisis."""

    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_date', 'reason']
        widgets = {
            'appointment_date': DateTimeLocalInput(),
            'reason': forms.Textarea(attrs={'rows': 3}),
        }

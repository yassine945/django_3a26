from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.generic import CreateView, DetailView, ListView

from AccountApp.models import Patient

from .forms import AppointmentForm
from .models import Appointment, Status

# Valeur capturée dans l'URL (re_path) -> statut du modèle
STATUTS_URL = {
    'en-attente': Status.PENDING,
    'confirme': Status.CONFIRMED,
    'annule': Status.CANCELLED,
}


# =============================================================================
# IV.5 : liste des rendez-vous selon le statut (route déclarée avec re_path)
# =============================================================================
def rdv_par_statut(request, status):
    statut = STATUTS_URL[status]
    rendez_vous = Appointment.objects.filter(status=statut).select_related('doctor', 'patient')
    context = {
        'rendez_vous': rendez_vous,
        'statut': statut,
        'statut_label': Status(statut).label,
    }
    return render(request, 'AppointmentApp/rdv_par_statut.html', context)


# =============================================================================
# V. CRUD -- AppointmentApp
# =============================================================================
class AppointmentListView(ListView):
    """V.13 : liste des rendez-vous."""
    model = Appointment
    template_name = 'AppointmentApp/appointment_list.html'
    context_object_name = 'appointments'

    def get_queryset(self):
        return Appointment.objects.select_related('doctor', 'patient').order_by('appointment_date')


class AppointmentDetailView(DetailView):
    """V.14 : détails d'un rendez-vous (route detail/<int:pk>/)."""
    model = Appointment
    template_name = 'AppointmentApp/appointment_detail.html'
    context_object_name = 'appointment'

    def get_queryset(self):
        return Appointment.objects.select_related('doctor', 'patient')


class PrendreRdv(CreateView):
    """V.15 : prise de rendez-vous par le patient de l'URL (<int:patient_id>/nouveau/)."""
    model = Appointment
    form_class = AppointmentForm  # fields = ['doctor', 'appointment_date', 'reason']
    template_name = 'AppointmentApp/prendre_rdv.html'

    def dispatch(self, request, *args, **kwargs):
        self.patient = get_object_or_404(Patient, pk=kwargs['patient_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['patient'] = self.patient
        return context

    def form_valid(self, form):
        # Le patient n'est pas choisi dans le formulaire : c'est celui de l'URL
        form.instance.patient = self.patient
        form.instance.status = Status.PENDING
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('mes_rdv', kwargs={'patient_id': self.patient.pk})

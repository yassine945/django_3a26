from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from AppointmentApp.forms import DateTimeLocalInput
from AppointmentApp.models import Appointment, Status

from .models import Doctor, Patient, Specialty


# =============================================================================
# Accueil
# =============================================================================
def home(request):
    return render(request, 'AccountApp/home.html')


# =============================================================================
# IV. Front-Office -- Function-Based Views
# =============================================================================
def bonjour(request, classe):
    """IV.2 : « Bonjour <classe> », classe récupérée depuis l'URL (<str:classe>)."""
    return HttpResponse(f"Bonjour {classe}")


def list_medecin_fbv(request):
    """IV.3 : liste des médecins (vue fonction), triée par username."""
    medecins = Doctor.objects.all().order_by('username').prefetch_related('specialties')
    context = {'medecins': medecins}
    return render(request, 'AccountApp/list_medecins.html', context)


def detail_medecin(request, pk):
    """IV.4 : infos d'un médecin, ses spécialités, ses rendez-vous et les patients."""
    try:
        medecin = Doctor.objects.get(pk=pk)
    except Doctor.DoesNotExist:
        raise Http404("Ce médecin n'existe pas")
    rendez_vous = medecin.appointments.select_related('patient').order_by('appointment_date')
    context = {
        'medecin': medecin,
        'specialites': medecin.specialties.all(),
        'rendez_vous': rendez_vous,
    }
    return render(request, 'AccountApp/detail_medecin.html', context)


def detail_rdv(request, patient_id, rdv_id):
    """IV.7 : détails d'un rendez-vous du patient.
    404 si le rendez-vous n'existe pas ou n'appartient pas à ce patient."""
    patient = get_object_or_404(Patient, pk=patient_id)
    try:
        rdv = Appointment.objects.select_related('doctor').get(pk=rdv_id, patient=patient)
    except Appointment.DoesNotExist:
        raise Http404("Ce rendez-vous n'existe pas pour ce patient")
    return render(request, 'AccountApp/detail_rdv.html', {'rdv': rdv, 'patient': patient})


# =============================================================================
# V. Vues génériques et formulaires -- CRUD AccountApp
# =============================================================================
class ListMedecin(ListView):
    """V.8 : ListMedecin réécrite avec ListView (même gabarit que la partie IV)."""
    model = Doctor
    template_name = 'AccountApp/list_medecins.html'
    context_object_name = 'medecins'

    def get_queryset(self):
        return Doctor.objects.order_by('username').prefetch_related('specialties')


class ListPatient(ListView):
    """V.9 : liste des patients, avec un lien « Mes rendez-vous »."""
    model = Patient
    template_name = 'AccountApp/list_patients.html'
    context_object_name = 'patients'

    def get_queryset(self):
        return Patient.objects.order_by('username')


class PatientMixin:
    """Récupère le patient de l'URL (404 s'il n'existe pas) et l'ajoute au contexte."""

    def get_patient(self):
        if not hasattr(self, 'patient'):
            self.patient = get_object_or_404(Patient, pk=self.kwargs['patient_id'])
        return self.patient

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['patient'] = self.get_patient()
        return context


class MesRdv(PatientMixin, ListView):
    """V.9.2 : tous les rendez-vous du patient, triés par appointment_date."""
    model = Appointment
    template_name = 'AccountApp/mes_rdv.html'
    context_object_name = 'rendez_vous'

    def get_queryset(self):
        return (
            Appointment.objects.filter(patient=self.get_patient())
            .select_related('doctor')
            .order_by('appointment_date')
        )


class UpdateRdv(PatientMixin, UpdateView):
    """V.10 : le patient modifie la date et le motif (pas le statut),
    uniquement tant que le rendez-vous est « En attente »."""
    model = Appointment
    fields = ['appointment_date', 'reason']
    template_name = 'AccountApp/update_rdv.html'
    context_object_name = 'rdv'

    def get_queryset(self):
        return Appointment.objects.filter(patient=self.get_patient(), status=Status.PENDING)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['appointment_date'].widget = DateTimeLocalInput()
        return form

    def get_success_url(self):
        return reverse('mes_rdv', kwargs={'patient_id': self.get_patient().pk})


@require_POST
def annuler_rdv(request, patient_id, pk):
    """V.11 : bouton « Annuler » (POST + csrf_token) : le statut passe à « Annulé »."""
    rdv = get_object_or_404(Appointment, pk=pk, patient_id=patient_id)
    if rdv.status != Status.CANCELLED:
        rdv.status = Status.CANCELLED
        rdv.save(update_fields=['status', 'updated_at'])
    return redirect('mes_rdv', patient_id=patient_id)


class DeleteRdv(PatientMixin, DeleteView):
    """V.12 : page de confirmation puis retour à la liste des patients."""
    model = Appointment
    template_name = 'AccountApp/delete_rdv.html'
    context_object_name = 'rdv'
    success_url = reverse_lazy('liste_patients')

    def get_queryset(self):
        return Appointment.objects.filter(patient=self.get_patient()).select_related('doctor')


# =============================================================================
# Spécialités (séances précédentes)
# =============================================================================
class ListSpecialties(ListView):
    model = Specialty
    template_name = 'AccountApp/list_specialites.html'
    context_object_name = 'specialites'


class AddSpecialty(CreateView):
    model = Specialty
    fields = ['name']
    template_name = 'AccountApp/add_specialite.html'
    success_url = reverse_lazy('liste_specialites')


def detail_specialty(request, id):
    specialite = get_object_or_404(Specialty, pk=id)
    medecins = specialite.doctors.order_by('username')
    return render(
        request,
        'AccountApp/detail_specialite.html',
        {'specialite': specialite, 'medecins': medecins},
    )

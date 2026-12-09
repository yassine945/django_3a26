from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AccountApp.models import Doctor, Patient

from .models import Appointment, Status


class BaseTestCase(TestCase):
    def setUp(self):
        self.patient = Patient.objects.create_user(
            username='patient-one', password='x', national_id='12345678',
            phone='87654321', birth_date=date(2000, 1, 1),
        )
        self.doctor = Doctor.objects.create_user(
            username='doctor-one', password='x', license_number='123456', phone='11223344',
        )
        self.rdv = Appointment.objects.create(
            reason='Consultation', doctor=self.doctor, patient=self.patient,
            appointment_date=timezone.now() + timedelta(days=1),
        )


class AppointmentModelTests(BaseTestCase):
    def test_default_values_and_str(self):
        self.assertEqual(self.rdv.status, Status.PENDING)
        self.assertEqual(self.rdv.duration_minutes, 30)
        self.assertIn('patient-one', str(self.rdv))
        self.assertIn('doctor-one', str(self.rdv))

    def test_new_appointment_in_the_past_is_rejected(self):
        rdv = Appointment(reason='x', doctor=self.doctor, patient=self.patient,
                          appointment_date=timezone.now() - timedelta(hours=1))
        with self.assertRaises(ValidationError):
            rdv.full_clean()

    def test_past_appointment_stays_editable_if_date_unchanged(self):
        Appointment.objects.filter(pk=self.rdv.pk).update(
            appointment_date=timezone.now() - timedelta(days=1))
        self.rdv.refresh_from_db()
        self.rdv.status = Status.CONFIRMED
        self.rdv.full_clean()  # ne lève pas d'erreur

    def test_same_doctor_same_date_is_rejected(self):
        rdv = Appointment(reason='x', doctor=self.doctor, patient=self.patient,
                          appointment_date=self.rdv.appointment_date)
        with self.assertRaises(ValidationError):
            rdv.full_clean()

    def test_prescription_must_be_pdf(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.rdv.prescription = SimpleUploadedFile('ordonnance.png', b'data')
        with self.assertRaises(ValidationError):
            self.rdv.full_clean()


class AppointmentViewsTests(BaseTestCase):
    def test_list_and_detail(self):
        response = self.client.get(reverse('appointment_list'))
        self.assertContains(response, reverse('appointment_detail', args=[self.rdv.pk]))
        response = self.client.get(reverse('appointment_detail', args=[self.rdv.pk]))
        self.assertContains(response, 'Consultation')
        self.assertContains(response, 'Aucune ordonnance')
        self.assertEqual(self.client.get(reverse('appointment_detail', args=[9999])).status_code, 404)

    def test_re_path_status_urls(self):
        Appointment.objects.create(reason='Confirmé', doctor=self.doctor, patient=self.patient,
                                   status=Status.CONFIRMED,
                                   appointment_date=timezone.now() + timedelta(days=2))
        response = self.client.get('/rdv/rendez-vous/confirme/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.resolver_match.kwargs, {'status': 'confirme'})
        self.assertEqual([r.status for r in response.context['rendez_vous']], [Status.CONFIRMED])
        self.assertEqual(self.client.get('/rdv/rendez-vous/en-attente/').status_code, 200)
        self.assertEqual(self.client.get('/rdv/rendez-vous/annule/').status_code, 200)
        for url in ('inconnu/', 'confirme/extra/', 'Confirme/', 'confirmetruc/'):
            self.assertEqual(self.client.get('/rdv/rendez-vous/' + url).status_code, 404, url)

    def test_prendre_rdv_attaches_patient_from_url_with_pending_status(self):
        when = timezone.localtime(timezone.now() + timedelta(days=3)).replace(second=0, microsecond=0)
        response = self.client.post(
            reverse('prendre_rdv', args=[self.patient.pk]),
            {'doctor': self.doctor.pk, 'appointment_date': when.strftime('%Y-%m-%dT%H:%M'),
             'reason': 'Nouveau', 'status': Status.CONFIRMED},
        )
        self.assertRedirects(response, reverse('mes_rdv', args=[self.patient.pk]))
        rdv = Appointment.objects.get(reason='Nouveau')
        self.assertEqual(rdv.patient, self.patient)
        self.assertEqual(rdv.status, Status.PENDING)

    def test_prendre_rdv_form_fields_and_unknown_patient(self):
        response = self.client.get(reverse('prendre_rdv', args=[self.patient.pk]))
        self.assertEqual(list(response.context['form'].fields), ['doctor', 'appointment_date', 'reason'])
        self.assertEqual(self.client.get(reverse('prendre_rdv', args=[9999])).status_code, 404)


class AppointmentAdminTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = get_user_model().objects.create_superuser('admin', 'a@a.tn', 'pass')
        self.client.force_login(self.admin)
        self.url = reverse('admin:AppointmentApp_appointment_changelist')

    def test_changelist_search_and_filters(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.url, {'q': '12345678'}).status_code, 200)
        for value in ('today', 'week', 'upcoming'):
            self.assertEqual(self.client.get(self.url, {'periode': value}).status_code, 200)
        response = self.client.get(self.url, {'periode': 'upcoming'})
        self.assertEqual(response.context['cl'].result_count, 1)

    def test_add_and_change_forms(self):
        self.assertEqual(self.client.get(reverse('admin:AppointmentApp_appointment_add')).status_code, 200)
        url = reverse('admin:AppointmentApp_appointment_change', args=[self.rdv.pk])
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_confirm_and_cancel_actions(self):
        for action, expected in (('confirmer_rdv', Status.CONFIRMED), ('annuler_rdv', Status.CANCELLED)):
            self.client.post(self.url, {'action': action, '_selected_action': [self.rdv.pk]})
            self.rdv.refresh_from_db()
            self.assertEqual(self.rdv.status, expected)

from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AppointmentApp.models import Appointment, Status

from .models import Doctor, Patient, Specialty


def make_patient(username='patient-one', cin='12345678', **extra):
    return Patient.objects.create_user(
        username=username, password='test-password', national_id=cin,
        phone='87654321', birth_date=date(2000, 1, 1), **extra,
    )


def make_doctor(username='doctor-one', licence='123456', **extra):
    return Doctor.objects.create_user(
        username=username, password='test-password', license_number=licence,
        phone='11223344', **extra,
    )


class ModelValidationTests(TestCase):
    def test_patient_cin_phone_and_birth_date_are_validated(self):
        patient = Patient(username='p', national_id='12AB', phone='123',
                          birth_date=timezone.localdate())
        with self.assertRaises(ValidationError) as ctx:
            patient.full_clean()
        self.assertIn('national_id', ctx.exception.message_dict)
        self.assertIn('phone', ctx.exception.message_dict)
        self.assertIn('birth_date', ctx.exception.message_dict)

    def test_doctor_license_number_must_have_6_characters(self):
        doctor = Doctor(username='d', license_number='123', phone='12345678')
        with self.assertRaises(ValidationError) as ctx:
            doctor.full_clean()
        self.assertIn('license_number', ctx.exception.message_dict)

    def test_patient_pk_is_user_ptr(self):
        patient = make_patient()
        self.assertEqual(patient.pk, patient.user_ptr_id)


class FunctionBasedViewsTests(TestCase):
    def test_bonjour(self):
        response = self.client.get(reverse('bonjour', args=['3A26']))
        self.assertContains(response, 'Bonjour 3A26')

    def test_list_medecin_fbv_and_listview_are_ordered_by_username(self):
        cardio = Specialty.objects.create(name='Cardiologie')
        make_doctor('z-doctor', '123456').specialties.add(cardio)
        make_doctor('a-doctor', '654321').specialties.add(cardio)
        for name in ('liste_medecins_fbv', 'liste_medecins'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'Cardiologie')
            self.assertLess(response.content.index(b'a-doctor'), response.content.index(b'z-doctor'))

    def test_list_medecin_empty(self):
        self.assertContains(self.client.get(reverse('liste_medecins')), 'Aucun médecin trouvé.')

    def test_detail_medecin_shows_appointments_and_patients_or_404(self):
        doctor = make_doctor()
        patient = make_patient()
        Appointment.objects.create(doctor=doctor, patient=patient, reason='x',
                                   appointment_date=timezone.now() + timedelta(days=1))
        response = self.client.get(reverse('detail_medecin', args=[doctor.pk]))
        self.assertContains(response, patient.username)
        self.assertContains(response, patient.national_id)
        self.assertEqual(self.client.get(reverse('detail_medecin', args=[9999])).status_code, 404)


class MesRdvTests(TestCase):
    def setUp(self):
        self.patient = make_patient()
        self.other_patient = make_patient('patient-two', '23456789')
        self.doctor = make_doctor()
        self.rdv = Appointment.objects.create(
            reason='Consultation', doctor=self.doctor, patient=self.patient,
            appointment_date=timezone.now() + timedelta(days=1),
        )
        Appointment.objects.create(
            reason='Autre patient', doctor=self.doctor, patient=self.other_patient,
            appointment_date=timezone.now() + timedelta(days=2),
        )

    def test_list_patients_links_to_mes_rdv(self):
        response = self.client.get(reverse('liste_patients'))
        self.assertContains(response, f'href="{reverse("mes_rdv", args=[self.patient.pk])}">Mes rendez-vous</a>')

    def test_mes_rdv_lists_only_the_patient_appointments(self):
        response = self.client.get(reverse('mes_rdv', args=[self.patient.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['rendez_vous']), [self.rdv])
        self.assertContains(response, 'En attente')
        self.assertContains(response, reverse('update_rdv', args=[self.patient.pk, self.rdv.pk]))
        self.assertContains(response, reverse('detail_rdv', args=[self.patient.pk, self.rdv.pk]))

    def test_mes_rdv_unknown_patient_404(self):
        self.assertEqual(self.client.get(reverse('mes_rdv', args=[9999])).status_code, 404)

    def test_detail_rdv_only_for_owner(self):
        response = self.client.get(reverse('detail_rdv', args=[self.patient.pk, self.rdv.pk]))
        self.assertContains(response, 'Aucune ordonnance')
        response = self.client.get(reverse('detail_rdv', args=[self.other_patient.pk, self.rdv.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.get(reverse('detail_rdv', args=[self.patient.pk, 9999])).status_code, 404)

    def test_update_pending_appointment(self):
        new_date = (timezone.now() + timedelta(days=5)).replace(second=0, microsecond=0)
        response = self.client.post(
            reverse('update_rdv', args=[self.patient.pk, self.rdv.pk]),
            {'appointment_date': timezone.localtime(new_date).strftime('%Y-%m-%dT%H:%M'),
             'reason': 'Modifié', 'status': Status.CONFIRMED},
        )
        self.assertRedirects(response, reverse('mes_rdv', args=[self.patient.pk]))
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.reason, 'Modifié')
        self.assertEqual(self.rdv.appointment_date, new_date)
        self.assertEqual(self.rdv.status, Status.PENDING)  # le statut n'est pas modifiable

    def test_update_rejects_past_date(self):
        past = timezone.localtime(timezone.now() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(
            reverse('update_rdv', args=[self.patient.pk, self.rdv.pk]),
            {'appointment_date': past, 'reason': 'x'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'postérieure à maintenant')

    def test_update_not_possible_when_not_pending(self):
        self.rdv.status = Status.CONFIRMED
        self.rdv.save()
        url = reverse('update_rdv', args=[self.patient.pk, self.rdv.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_cancel_with_post_disables_button(self):
        url = reverse('annuler_rdv', args=[self.patient.pk, self.rdv.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(url)
        self.assertRedirects(response, reverse('mes_rdv', args=[self.patient.pk]))
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.status, Status.CANCELLED)
        self.assertContains(self.client.get(reverse('mes_rdv', args=[self.patient.pk])), 'disabled')

    def test_delete_with_confirmation_then_redirect_to_patients(self):
        url = reverse('delete_rdv', args=[self.patient.pk, self.rdv.pk])
        self.assertContains(self.client.get(url), 'Oui, supprimer')
        self.assertRedirects(self.client.post(url), reverse('liste_patients'))
        self.assertFalse(Appointment.objects.filter(pk=self.rdv.pk).exists())

    def test_cannot_delete_other_patient_appointment(self):
        url = reverse('delete_rdv', args=[self.other_patient.pk, self.rdv.pk])
        self.assertEqual(self.client.post(url).status_code, 404)


class SpecialtyViewsTests(TestCase):
    def test_create_list_and_detail(self):
        response = self.client.post(reverse('ajouter_specialite'), {'name': 'Neurologie'})
        self.assertRedirects(response, reverse('liste_specialites'))
        spec = Specialty.objects.get(name='Neurologie')
        self.assertContains(self.client.get(reverse('liste_specialites')), 'Neurologie')
        self.assertContains(self.client.get(reverse('detail_specialite', args=[spec.pk])), 'Neurologie')
        self.assertEqual(self.client.get(reverse('detail_specialite', args=[9999])).status_code, 404)


class AdminTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.admin = get_user_model().objects.create_superuser('admin', 'a@a.tn', 'pass')
        self.client.force_login(self.admin)

    def test_admin_pages_load(self):
        doctor = make_doctor()
        patient = make_patient()
        for url in (
            reverse('admin:AccountApp_doctor_changelist'),
            reverse('admin:AccountApp_doctor_add'),
            reverse('admin:AccountApp_doctor_change', args=[doctor.pk]),
            reverse('admin:AccountApp_patient_changelist'),
            reverse('admin:AccountApp_patient_add'),
            reverse('admin:AccountApp_patient_change', args=[patient.pk]),
            reverse('admin:AccountApp_specialty_changelist'),
            reverse('admin:AccountApp_user_add'),
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_business_ids_are_readonly_after_creation(self):
        patient = make_patient()
        response = self.client.get(reverse('admin:AccountApp_patient_change', args=[patient.pk]))
        self.assertNotContains(response, 'name="national_id"')
        response = self.client.get(reverse('admin:AccountApp_patient_add'))
        self.assertContains(response, 'name="national_id"')

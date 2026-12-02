from django.test import TestCase
from django.urls import reverse

from .models import Doctor, Speciality


class ListMedecinsTests(TestCase):
    def test_lists_doctors_in_username_order_with_their_specialities(self):
        speciality = Speciality.objects.create(name="Cardiologie")
        for username, license_number in (
            ("z-doctor", "123456"),
            ("a-doctor", "654321"),
        ):
            doctor = Doctor.objects.create_user(
                username=username,
                password="test-password",
                license_number=license_number,
                phone="12345678",
            )
            doctor.specialities.add(speciality)

        response = self.client.get(reverse("list_medecins"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cardiologie")
        self.assertLess(
            response.content.index(b"a-doctor"),
            response.content.index(b"z-doctor"),
        )

    def test_speciality_name_links_to_its_detail_page(self):
        speciality = Speciality.objects.create(name="A1")

        response = self.client.get(reverse("listespecialities"))

        self.assertNotContains(response, "<form")
        self.assertContains(response, reverse("add_speciality"))
        detail_url = reverse("detail_speciality", args=[speciality.pk])
        self.assertContains(response, f'href="{detail_url}">A1</a>')
        self.assertContains(self.client.get(detail_url), "<h1>A1</h1>", html=True)

    def test_speciality_form_saves_a_valid_name(self):
        response = self.client.post(
            reverse("add_speciality"),
            {"name": "Neurologie"},
        )

        self.assertRedirects(response, reverse("listespecialities"))
        self.assertTrue(Speciality.objects.filter(name="Neurologie").exists())

    def test_speciality_form_displays_validation_errors(self):
        response = self.client.post(reverse("add_speciality"), {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Speciality.objects.exists())
        self.assertContains(response, "This field is required.")

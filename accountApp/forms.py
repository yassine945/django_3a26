from django import forms

from .models import Speciality


class SpecialityForm(forms.ModelForm):
    class Meta:
        model = Speciality
        fields = ["name"]

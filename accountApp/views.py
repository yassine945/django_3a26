from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponse

from .forms import SpecialityForm
from .models import Doctor, Speciality


def home(request, name="Guest"):
    return HttpResponse(f"Welcome {name} !")


def listespecialities(request):
    liste = Speciality.objects.all()
    return render(request, "accountApp/listespecialities.html", {"liste": liste})


def add_speciality(request):
    if request.method == "POST":
        form = SpecialityForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("listespecialities")
    else:
        form = SpecialityForm()

    return render(
        request,
        "accountApp/add_speciality.html",
        {"form": form},
    )


def list_medecins(request):
    medecins = Doctor.objects.prefetch_related("specialities").order_by("username")
    return render(request, "accountApp/list_medecins.html", {"medecins": medecins})


def detail_speciality(request, speciality_id):
    speciality = get_object_or_404(
        Speciality.objects.prefetch_related("doctors"),
        pk=speciality_id,
    )
    return render(
        request,
        "accountApp/details_speciality.html",
        {"speciality": speciality},
    )
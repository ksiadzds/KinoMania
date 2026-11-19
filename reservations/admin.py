from django.contrib import admin, messages
from django.contrib.admin.utils import unquote
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseNotAllowed, HttpResponseRedirect
from django.urls import path, reverse
from django.utils.formats import localize
from django.utils.timezone import template_localtime

from repertoire.kwoty import formatuj_kwote

from .models import Rezerwacja


@admin.register(Rezerwacja)
class RezerwacjaAdmin(admin.ModelAdmin):
    list_display = (
        "opis_seansu",
        "uzytkownik",
        "ilosc_miejsc",
        "status_rezerwacji",
        "kwota",
        "czas_utworzenia",
    )
    list_per_page = 10
    list_filter = ("status", "seans__czas_rozpoczecia")
    search_fields = ("uzytkownik__username", "seans__film__tytul")
    ordering = ("pk",)
    # Wariant 1: bez akcji zbiorczych, w tym bez domyślnego usuwania.
    actions = None

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("seans", "seans__film", "uzytkownik")
        )

    def get_readonly_fields(self, request, obj=None):
        return ("seans", "uzytkownik", "ilosc_miejsc", "status")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        # Sam widok usuwania rezerwacji odmawia. Uprawnienie zostaje, żeby
        # usunięcie seansu albo konta mogło kaskadowo zabrać rezerwacje.
        return super().has_delete_permission(request, obj)

    def delete_view(self, request, object_id, extra_context=None):
        raise PermissionDenied

    def delete_model(self, request, obj):
        raise PermissionDenied

    def delete_queryset(self, request, queryset):
        raise PermissionDenied

    def get_urls(self):
        urls = [
            path(
                "<path:object_id>/anuluj/",
                self.admin_site.admin_view(self.anuluj_widok),
                name="reservations_rezerwacja_anuluj",
            ),
        ]
        return urls + super().get_urls()

    def change_view(self, request, object_id, form_url="", extra_context=None):
        # Zwykły POST nie wchodzi w zapis Admina. Anulowanie ma osobny adres.
        if request.method == "POST":
            rezerwacja = self.get_object(request, unquote(object_id))
            if not self.has_change_permission(request, rezerwacja):
                raise PermissionDenied
            return HttpResponseNotAllowed(["GET", "HEAD"])
        dodatkowe = {
            "show_save": False,
            "show_save_and_continue": False,
            "show_save_and_add_another": False,
            "show_delete": False,
            "pokaz_anulowanie": False,
        }
        rezerwacja = self.get_object(request, unquote(object_id))
        if (
            rezerwacja is not None
            and rezerwacja.status == Rezerwacja.Status.POTWIERDZONA
            and self.has_change_permission(request, rezerwacja)
        ):
            dodatkowe["pokaz_anulowanie"] = True
        if extra_context:
            dodatkowe.update(extra_context)
        return super().change_view(request, object_id, form_url, dodatkowe)

    def anuluj_widok(self, request, object_id):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        if not self.has_change_permission(request):
            raise PermissionDenied
        rezerwacja = self.get_object(request, unquote(object_id))
        if rezerwacja is None:
            self.message_user(
                request,
                "Nie ma takiej rezerwacji.",
                level=messages.WARNING,
            )
            return HttpResponseRedirect(
                reverse("admin:reservations_rezerwacja_changelist")
            )
        zmieniono = Rezerwacja.objects.filter(
            pk=rezerwacja.pk,
            status=Rezerwacja.Status.POTWIERDZONA,
        ).update(status=Rezerwacja.Status.ANULOWANA)
        if zmieniono:
            self.message_user(request, "Rezerwacja została anulowana.")
        else:
            self.message_user(request, "Rezerwacja jest już anulowana.")
        return HttpResponseRedirect(
            reverse(
                "admin:reservations_rezerwacja_change",
                args=[rezerwacja.pk],
            )
        )

    @admin.display(description="Seans", ordering="seans")
    def opis_seansu(self, rezerwacja):
        seans = rezerwacja.seans
        return f"{seans.film} — {localize(template_localtime(seans.czas_rozpoczecia))}"

    @admin.display(description="Status", ordering="status")
    def status_rezerwacji(self, rezerwacja):
        return rezerwacja.get_status_display()

    @admin.display(description="Kwota")
    def kwota(self, rezerwacja):
        return formatuj_kwote(rezerwacja.kwota_grosze)

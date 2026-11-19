"""URLconf wyłącznie dla testów K09. Nie podłączać w config.urls."""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.urls import include, path


@login_required
def chroniony_cel(request):
    return HttpResponse(
        f"cel:{request.user.get_username()}:{request.GET.urlencode()}",
        content_type="text/plain; charset=utf-8",
    )


urlpatterns = [
    path("", include("catalog.urls")),
    # Nawigacja w base.html rozwiązuje repertoire:repertuar.
    path("repertuar/", include("repertoire.urls")),
    path("konto/", include("accounts.urls")),
    path("chroniony/", chroniony_cel, name="chroniony"),
]

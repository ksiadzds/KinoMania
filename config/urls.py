"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from accounts import views as account_views
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

# Tytuł panelu: nagłówek strony i karta przeglądarki.
admin.site.site_header = "KinoMania panel"
admin.site.site_title = "KinoMania panel"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    # Dokumentacja API: schemat OpenAPI i interaktywny Swagger UI.
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/schema/swagger-ui/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    # [TODO] Omówić: rejestracja i uwierzytelnianie na django.contrib.auth. Rejestracja
    # i „Moje rezerwacje” są w accounts/urls.py, a logowanie i wylogowanie poniżej.
    path("konto/", include("accounts.urls")),
    # Logowanie: gotowy LoginView z django.contrib.auth z własnym szablonem.
    # redirect_authenticated_user odsyła zalogowanego na stronę główną.
    path(
        "konto/logowanie/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    # Wylogowanie przyjmuje tylko POST, więc w szablonie jest formularz, nie link.
    # Wylogowanie: własny widok logout_view, tylko POST.
    path(
        "konto/wylogowanie/",
        account_views.logout_view,
        name="logout",
    ),
    path("", include("catalog.urls")),
    path("", include("repertoire.urls")),
    path("", include("reservations.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

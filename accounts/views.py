from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

KOMUNIKAT_REJESTRACJI = (
    "Konto zostało utworzone. Zaloguj się, aby korzystać z serwisu."
)


@sensitive_post_parameters()
@never_cache
@csrf_protect
def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, KOMUNIKAT_REJESTRACJI)
            return redirect("accounts:login")
    else:
        form = UserCreationForm()
    return render(request, "accounts/register.html", {"form": form})

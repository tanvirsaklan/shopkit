from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from tracking.services import track

from .forms import LoginForm, RegisterForm


def _next(request, default="store:home"):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return default


def register(request):
    if request.user.is_authenticated:
        return redirect("store:home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="accounts.backends.EmailOrPhoneBackend")
        track(request, "CompleteRegistration", contact={"email": user.email, "phone": user.phone, "name": user.full_name})
        messages.success(request, "Welcome! Your account is ready.")
        return redirect(_next(request))
    return render(request, "accounts/register.html", {"form": form, "next": request.GET.get("next", "")})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("store:home")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["identifier"], password=form.cleaned_data["password"])
        if user:
            login(request, user)
            return redirect(_next(request))
        form.add_error(None, "Email/phone or password is incorrect.")
    return render(request, "accounts/login.html", {"form": form, "next": request.GET.get("next", "")})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("store:home")


@login_required
def profile(request):
    orders = request.user.orders.prefetch_related("items").order_by("-created_at")
    return render(request, "accounts/profile.html", {"orders": orders})

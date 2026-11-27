from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm

from .models import User


class AdminCreateForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "phone", "full_name")


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = AdminCreateForm
    ordering = ("-date_joined",)
    list_display = ("email", "phone", "full_name", "is_staff", "date_joined")
    search_fields = ("email", "phone", "full_name")
    fieldsets = (
        (None, {"fields": ("email", "phone", "password")}),
        ("Personal", {"fields": ("full_name",)}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "phone", "full_name", "password1", "password2")}),)

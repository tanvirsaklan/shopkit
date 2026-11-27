from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q

from .models import normalize_phone


class EmailOrPhoneBackend(ModelBackend):
    """Authenticate with either e-mail or phone number plus password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None
        ident = username.strip()
        User = get_user_model()
        user = User.objects.filter(Q(email__iexact=ident) | Q(phone=normalize_phone(ident))).first()
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

"""
Settings. EVERYTHING customer-specific comes from the .env file (see .env.example).
You normally never edit this file for a new customer.
"""
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

from config.env import env, env_bool, env_float, env_int, env_list  # noqa: E402

# ---------------------------------------------------------------- core
SECRET_KEY = env("SECRET_KEY", "dev-insecure-change-me")
DEBUG = env_bool("DEBUG", False)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "")
SITE_URL = env("SITE_URL", "http://localhost:8000").rstrip("/")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "store",
    "dashboard",
    "tracking",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "tracking.middleware.TrackingMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "store.context_processors.site",
    ]},
}]

DATABASES = {"default": dj_database_url.parse(
    env("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600)}

# ---------------------------------------------------------------- auth
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["accounts.backends.EmailOrPhoneBackend"]
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "store:home"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------- i18n
LANGUAGE_CODE = env("LANGUAGE_CODE", "en-us")
TIME_ZONE = env("TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------- static / media
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
SERVE_MEDIA = env_bool("SERVE_MEDIA", True)  # set False when nginx serves /media/
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# ---------------------------------------------------------------- email
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = env_int("EMAIL_PORT", 587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", env("COMPANY_EMAIL", "shop@example.com"))

# ---------------------------------------------------------------- production hardening
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = env_bool("HTTPS", False)
    CSRF_COOKIE_SECURE = env_bool("HTTPS", False)
    SECURE_SSL_REDIRECT = env_bool("HTTPS", False)

# ================================================================ COMPANY (from .env)
COMPANY = {
    "name": env("COMPANY_NAME", "My Shop"),
    "legal_name": env("COMPANY_LEGAL_NAME", env("COMPANY_NAME", "My Shop")),
    "tagline": env("COMPANY_TAGLINE", "Good things, delivered."),
    "about": env("COMPANY_ABOUT", ""),
    "email": env("COMPANY_EMAIL", ""),
    "phone": env("COMPANY_PHONE", ""),
    "whatsapp": env("COMPANY_WHATSAPP", ""),      # digits with country code, e.g. 8801XXXXXXXXX
    "address": env("COMPANY_ADDRESS", ""),
    "city": env("COMPANY_CITY", ""),
    "country": env("COMPANY_COUNTRY", ""),
    "hours": env("COMPANY_HOURS", ""),
    "tax_id": env("COMPANY_TAX_ID", ""),
    "facebook_url": env("FACEBOOK_URL", ""),
    "instagram_url": env("INSTAGRAM_URL", ""),
    "youtube_url": env("YOUTUBE_URL", ""),
    "tiktok_url": env("TIKTOK_URL", ""),
    "twitter_url": env("TWITTER_URL", ""),
}
FACEBOOK_PAGE_USERNAME = env("FACEBOOK_PAGE_USERNAME", "")
INSTAGRAM_USERNAME = env("INSTAGRAM_USERNAME", "")

# ================================================================ CHAT ICONS (from .env)
CHAT = {
    "show": env_bool("CHAT_ICON_SHOW", False),
    "icons": env_list("CHAT_ICON_LIST", ""),
    "links": env_list("CHAT_ICON_BG_LINKERS", ""),
    "greeting": env("CHAT_GREETING", "Hi! I have a question about your products."),
}

# ================================================================ META (Facebook / Instagram / WhatsApp)
META = {
    "pixel_id": env("META_PIXEL_ID", ""),
    "access_token": env("META_ACCESS_TOKEN", ""),          # Conversions API token
    "test_event_code": env("META_TEST_EVENT_CODE", ""),
    "api_version": env("META_API_VERSION", "v21.0"),
    "webhook_verify_token": env("META_WEBHOOK_VERIFY_TOKEN", ""),
    "app_secret": env("META_APP_SECRET", ""),
    "domain_verification": env("META_DOMAIN_VERIFICATION", ""),
}

# ================================================================ THEME + SHOP (from .env)
THEME = {
    "name": env("THEME", "default"),       # default | ocean | sunset | forest | mono | rose  (see main.css)
    "mode": env("THEME_MODE", "light"),    # light | dark | auto
    "shape": env("THEME_SHAPE", "soft"),   # soft | sharp | pill
}
SHOP = {
    "currency_symbol": env("CURRENCY_SYMBOL", "$"),
    "currency_code": env("CURRENCY_CODE", "USD"),
    "shipping_flat": env_float("SHIPPING_FLAT_FEE", 0),
    "free_shipping_over": env_float("FREE_SHIPPING_OVER", 0),   # 0 = never free
    "low_stock": env_int("LOW_STOCK_THRESHOLD", 5),
    "search_min_chars": env_int("SEARCH_MIN_CHARS", 3),
    "per_page": env_int("PRODUCTS_PER_PAGE", 12),
    "checkout_requires_login": env_bool("CHECKOUT_REQUIRES_LOGIN", True),
    "payment_methods": env_list("PAYMENT_METHODS", "cod"),
}

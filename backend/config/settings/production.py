from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403

DEBUG = False

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Refuse to boot in production with the insecure fallback secrets from
# base.py — those defaults exist purely so `manage.py` doesn't crash
# before a developer has copied .env.example, and must never reach a real
# deployment.
_INSECURE_DEFAULTS = {
    "SECRET_KEY": "dev-insecure-key-override-in-env",
}
for _setting_name, _insecure_value in _INSECURE_DEFAULTS.items():
    if globals().get(_setting_name) == _insecure_value:
        raise ImproperlyConfigured(
            f"{_setting_name} is still set to its insecure development default. "
            f"Set a real value via the {_setting_name} environment variable "
            "before running with DJANGO_ENV=production."
        )

if SIMPLE_JWT["SIGNING_KEY"] == _INSECURE_DEFAULTS["SECRET_KEY"]:
    raise ImproperlyConfigured(
        "JWT_SECRET_KEY is not set (and is falling back to SECRET_KEY's insecure "
        "default). Set a real, different value via the JWT_SECRET_KEY "
        "environment variable before running with DJANGO_ENV=production."
    )

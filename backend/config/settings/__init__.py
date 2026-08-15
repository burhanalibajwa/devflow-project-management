import os

# Allows `DJANGO_SETTINGS_MODULE=config.settings` to work while still
# splitting settings into base / development / production files.
_env = os.environ.get("DJANGO_ENV", "development")

if _env == "production":
    from .production import *  # noqa: F401,F403
else:
    from .development import *  # noqa: F401,F403

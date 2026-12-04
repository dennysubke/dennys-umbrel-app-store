import os
from urllib.parse import urlsplit

from lms_core.settings import *  # noqa: F403

FRONTEND_URL = FRONTEND_URL.rstrip("/")
public_host = urlsplit(FRONTEND_URL).hostname
ALLOWED_HOSTS = [public_host, os.environ["UMBREL_LAN_HOST"], "localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = [FRONTEND_URL]
CORS_ALLOWED_ORIGINS = [FRONTEND_URL]
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "tutorloom_session"
CSRF_COOKIE_NAME = "tutorloom_csrf"

# Without an SMTP server, keep invitation and reset messages private to the owner.
EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend" if os.environ.get("EMAIL_HOST")
    else "django.core.mail.backends.filebased.EmailBackend"
)
EMAIL_FILE_PATH = "/app/outbox"
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
EMAIL_TIMEOUT = 15

ROOT_URLCONF = "media_links"
STORAGES["default"] = {"BACKEND": "media_links.SignedFileStorage"}

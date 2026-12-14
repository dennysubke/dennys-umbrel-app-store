"""Use the HTTPS origin and a separate Django session on the shared Umbrel host."""
import os

from django.conf import settings
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
# Cookies are shared across ports. Keep other Django apps signed in.
settings.SESSION_COOKIE_NAME = "denny_floppy_sessionid"
django_app = get_wsgi_application()


def application(environ, start_response):
    # The only browser entry point is Umbrel's HTTPS proxy.
    environ["wsgi.url_scheme"] = "https"
    return django_app(environ, start_response)

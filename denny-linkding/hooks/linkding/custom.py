"""Django settings for the HTTPS-only Umbrel ingress."""
from .base import MIDDLEWARE as upstream_middleware

CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True


def umbrel_https(get_response):
    def middleware(request):
        # TLS terminates before the internal HTTP hop. The browser's Host
        # (including its port) remains authoritative for CSRF and bookmarklets.
        request.META["wsgi.url_scheme"] = "https"
        return get_response(request)

    return middleware


MIDDLEWARE = ["bookmarks.settings.custom.umbrel_https", *upstream_middleware]

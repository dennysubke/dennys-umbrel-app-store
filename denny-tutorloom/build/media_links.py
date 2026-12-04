"""Hand out expiring links for local uploads, as with TutorLoom's S3 backend."""
import mimetypes
from pathlib import PurePosixPath
from urllib.parse import quote, urlencode

from django.conf import settings
from django.core import signing
from django.core.files.storage import FileSystemStorage
from django.http import Http404, HttpResponse
from django.urls import include, path
from django.utils.http import content_disposition_header

SALT = "tutorloom.local-media"


class SignedFileStorage(FileSystemStorage):
    def url(self, name):
        token = signing.dumps(name, salt=SALT)
        return f"{settings.FRONTEND_URL}/media/{quote(name)}?{urlencode({'token': token})}"


def download(request, name):
    try:
        signed_name = signing.loads(request.GET.get("token", ""), salt=SALT, max_age=3600)
    except signing.BadSignature:
        raise Http404 from None
    if signed_name != name or name.startswith("/") or ".." in name.split("/") or "\\" in name:
        raise Http404

    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    inline = mime.startswith(("audio/", "video/", "image/")) or mime in {"application/pdf", "text/plain"}
    response = HttpResponse(content_type=mime if inline else "application/octet-stream")
    response["Content-Disposition"] = content_disposition_header(not inline, PurePosixPath(name).name)
    response["X-Accel-Redirect"] = "/_uploads/" + quote(name)
    return response


urlpatterns = [path("media/<path:name>", download), path("", include("lms_core.urls"))]

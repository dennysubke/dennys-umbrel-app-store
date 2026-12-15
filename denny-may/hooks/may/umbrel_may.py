"""Umbrel startup and HTTPS integration for May."""
from flask import abort, request
from flask_migrate import upgrade

from run import app
from app.models import AppSettings, Attachment, Document, Vehicle
from app.permissions import _acting_user


if __name__ == "__main__":
    with app.app_context():
        upgrade()
        if AppSettings.get("registration_enabled") is None:
            AppSettings.set("registration_enabled", "false")


# Umbrel terminates TLS. Scope both cookies to May because different apps
# on the same host share browser cookies even on different ports.
app.config.update(
    SESSION_COOKIE_NAME="__Host-denny-may",
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    REMEMBER_COOKIE_NAME="__Host-denny-may-remember",
    REMEMBER_COOKIE_SECURE=True,
    REMEMBER_COOKIE_SAMESITE="Lax",
)
upstream = app.wsgi_app


def https_app(environ, start_response):
    environ["wsgi.url_scheme"] = "https"
    return upstream(environ, start_response)


app.wsgi_app = https_app


@app.before_request
def protect_uploads():
    """Apply vehicle access to legacy upload links for ungrouped cars too."""
    if request.endpoint != "api.uploaded_file":
        return
    filename = request.view_args["filename"]
    branding = AppSettings.get_all_branding()
    if filename in (branding["logo_filename"], branding["favicon_filename"]):
        return
    user = _acting_user()
    if user is None:
        abort(404)
    linked = {v.id for v in Vehicle.query.filter_by(image_filename=filename)}
    linked.update(d.vehicle_id for d in Document.query.filter_by(filename=filename))
    for item in Attachment.query.filter_by(filename=filename):
        if item.vehicle_id:
            linked.add(item.vehicle_id)
        if item.fuel_log:
            linked.add(item.fuel_log.vehicle_id)
        if item.expense:
            linked.add(item.expense.vehicle_id)
    if not linked or not linked.issubset({v.id for v in user.get_all_vehicles()}):
        abort(404)

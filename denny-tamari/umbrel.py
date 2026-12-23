"""Serve Tamari on Umbrel's shared HTTPS hostname."""

from flask import flash, redirect, request
from flask_moment import moment
from markupsafe import Markup

from app import app

# Browser cookies are shared across ports on the same host.
app.config.update(
    SESSION_COOKIE_NAME="__Host-tamari_session",
    REMEMBER_COOKIE_NAME="__Host-tamari_remember",
)


@app.before_request
def reserve_demo_address():
    # Upstream resets this account's recipes and lists every 30 minutes.
    if request.method == "POST" and request.path in ("/register", "/account/preferences"):
        if request.form.get("email", "").strip().lower() == "demo@tamariapp.com":
            flash("This address is reserved for the Tamari demo. Use your own email address.")
            return redirect(request.path)


class LocalMoment(moment):
    # Tamari 1.8.1 uses Moment only for two dates in Account Preferences.
    # Render the existing timestamps without fetching a script from a CDN
    # every time the navigation bar loads.
    @classmethod
    def include_moment(cls):
        return Markup("""<script>
        document.addEventListener("DOMContentLoaded", () => {
            const fmt = new Intl.DateTimeFormat(undefined, {dateStyle: "long", timeStyle: "short"});
            for (const el of document.querySelectorAll(".flask-moment[data-timestamp]")) {
                el.textContent = fmt.format(new Date(el.dataset.timestamp));
                el.style.display = "";
            }
        });
        </script>""")


app.extensions["moment"] = LocalMoment

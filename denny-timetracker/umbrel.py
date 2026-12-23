"""Configure the Flask worker after TimeTracker's own migrations and user setup."""

import os


def post_worker_init(worker):
    from app import db
    from app.models import User

    # Browsers share cookies between ports on the same Umbrel host.
    app = worker.wsgi
    app.config.update(SESSION_COOKIE_NAME="__Host-timetracker_session",
                      REMEMBER_COOKIE_NAME="__Host-timetracker_remember")

    # The upstream container creates admin without a password. Reserve it for
    # the Umbrel owner before serving requests. Never replace a saved password.
    password = os.environ.pop("UMBREL_INITIAL_PASSWORD")
    with app.app_context():
        admin = User.query.filter_by(username="admin").with_for_update(of=User).one()
        if not admin.has_password and (admin.auth_provider or "local") == "local":
            admin.set_password(password)
            admin.password_change_required = True
            db.session.commit()

    # Compatibility fixes for 5.25.0. Recheck both on upstream upgrades.
    _calendar_bounds()
    _summary_charts(app)


def _calendar_bounds():
    """Match the local, timezone-naive timestamps stored by TimeTracker."""
    from app.models.calendar_event import CalendarEvent
    from app.utils.timezone import get_timezone_obj

    original = CalendarEvent.get_events_in_range

    def events(user_id, start_date, end_date, *args, **options):
        zone = get_timezone_obj()

        def local(value):
            if value.tzinfo is None:
                return value
            return value.astimezone(zone).replace(tzinfo=None)

        return original(user_id, local(start_date), local(end_date), *args, **options)

    CalendarEvent.get_events_in_range = staticmethod(events)


def _summary_charts(app):
    """The base template loads Chart.js below both summary chart scripts."""
    from jinja2 import ChoiceLoader, DictLoader

    env = app.jinja_env
    path = "reports/summary.html"
    source, _, _ = env.loader.get_source(env, path)
    if source.count("(function() {") == source.count("})();") == 2:
        source = source.replace("(function() {", 'document.addEventListener("DOMContentLoaded", function() {')
        source = source.replace("})();", "});")
        env.loader = ChoiceLoader([DictLoader({path: source}), env.loader])

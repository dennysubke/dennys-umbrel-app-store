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

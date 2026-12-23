"""Create the first owner before Gunicorn starts accepting requests."""

import os

from fittrackee import db
from fittrackee.cli.app import app
from fittrackee.application.models import AppConfig
from fittrackee.users.models import User
from fittrackee.users.users_service import UserManagerService


with app.app_context(), db.session.begin():
    settings = AppConfig.query.with_for_update().one()
    if User.query.first() is None:
        password = os.environ["INITIAL_PASSWORD"]
        if not password:
            raise RuntimeError("Missing initial owner password")
        # Use the same validation, password hashing and defaults as ftcli.
        owner, _ = UserManagerService("owner").create_user(
            email="owner@fittrackee.invalid", password=password,
            check_email=True, role="owner",
        )
        owner.language = "en"
        owner.timezone = "Europe/Berlin"
        owner.default_tile_provider = settings.default_tile_provider
        owner.is_active = True
        owner.confirmation_token = None
        # The account and registration limit commit together. Never reset
        # credentials, preferences or administrator changes on a restart.
        settings.max_users = 1
        settings.max_single_file_size = 20 * 1024 * 1024
        settings.max_zip_file_size = 100 * 1024 * 1024
        settings.file_limit_import = 100
        settings.about = (
            "[FitTrackee 1.4.0 source](https://github.com/SamR1/FitTrackee/tree/v1.4.0)"
            " · [Umbrel package and privacy review fix]"
            "(https://github.com/dennysubke/dennys-umbrel-app-store/tree/master/denny-fittrackee)"
        )

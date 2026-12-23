"""Separate Django cookies from other apps on the same Umbrel hostname."""
from WYGIWYH.settings import *  # noqa: F403

SESSION_COOKIE_NAME = "__Host-wygiwyh-session"
CSRF_COOKIE_NAME = "__Host-wygiwyh-csrf"
CSRF_COOKIE_SECURE = True

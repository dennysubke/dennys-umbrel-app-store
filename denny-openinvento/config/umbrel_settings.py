"""Keep the Django session distinct from other apps on the same Umbrel host."""
from openinvento.settings import *  # noqa: F403

SESSION_COOKIE_NAME = "__Host-denny-openinvento"

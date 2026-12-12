"""Provision the root organization using Zulip's create_realm actions."""
import os

from zerver.actions.create_realm import do_create_realm
from zerver.actions.create_user import do_create_user
from zerver.models import Realm, UserProfile

realm = Realm.objects.filter(string_id="").first()
if realm is None:
    realm = do_create_realm(string_id="", name="Umbrel", invite_required=True)

# Resume an interrupted first start. Count deactivated and renamed accounts too.
if not UserProfile.objects.filter(realm=realm, is_bot=False).exists():
    do_create_user(
        "admin@zulip.local",
        os.environ["INITIAL_OWNER_PASSWORD"],
        realm,
        "Umbrel Admin",
        role=UserProfile.ROLE_REALM_OWNER,
        realm_creation=True,
        tos_version=UserProfile.TOS_VERSION_BEFORE_FIRST_LOGIN,
        acting_user=None,
    )

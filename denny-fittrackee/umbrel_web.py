"""FitTrackee 1.4.0 client workaround for the first login. AGPL-3.0-only."""

import re
from pathlib import Path

from flask import Response, request
from fittrackee import create_app

app = create_app()

# Both App.vue and the pending privacy review fetch /api/config on reload.
# The client's deduplicator cancels the first request. The second only writes
# two fields into the still-missing config. Let the initial request finish.
# This is the equivalent of adding the following line at the beginning of
# GET_APPLICATION_PRIVACY_POLICY in fittrackee_client/src/store/modules/root/actions.ts
#     if (context.state.appLoading) return
# Review and the account's acceptance state are unchanged.
bundle, = Path(app.static_folder).glob("index-*.js")
client, changes = re.subn(
    rb"(\.GET_APPLICATION_PRIVACY_POLICY\]\((\w+)\)\{)",
    rb"\1if(\2.state.appLoading)return;",
    bundle.read_bytes(),
)
if changes != 1:
    raise RuntimeError("Review the privacy policy fix for this FitTrackee build")


@app.get("/static/" + bundle.name)
def serve_client():
    response = Response(client, mimetype="text/javascript")
    response.add_etag()
    response.cache_control.no_cache = True
    return response.make_conditional(request)

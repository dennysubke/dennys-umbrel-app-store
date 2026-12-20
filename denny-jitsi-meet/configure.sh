#!/bin/sh
set -eu
# Extend the image's existing 10-config oneshot. No XMPP listener is running yet.
/etc/s6-overlay/scripts/config
account=/var/lib/prosody/data/meet%2ejitsi/accounts/host.dat
if [ ! -s "$account" ]; then
  prosodyctl --config /run/prosody/config/prosody.cfg.lua register host meet.jitsi "${HOST_PASSWORD:?}"
  test -s "$account"
fi

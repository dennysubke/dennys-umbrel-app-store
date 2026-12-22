# Use the hostname on Umbrel's LAN certificate, including any mDNS suffix.
_keeper_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_KEEPER_HOST="${_keeper_host:-${DEVICE_DOMAIN_NAME}}"
unset _keeper_host

export APP_DENNY_KEEPER_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_KEEPER_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
# Keeper expects exactly 32 bytes encoded as base64 for CalDAV encryption.
_keeper_key=$(derive_entropy "app-${EXPORTS_APP_ID}-caldav")
if [ -n "$_keeper_key" ]; then
  export APP_DENNY_KEEPER_KEY="$(printf '%s' "$_keeper_key" | openssl dgst -sha256 -binary | openssl base64 -A)"
fi
unset _keeper_key

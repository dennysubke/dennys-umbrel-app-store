# Use the host on the LAN certificate, including an Avahi collision suffix.
_harbor_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HARBOR_HOST="${_harbor_host:-${DEVICE_DOMAIN_NAME}}"
unset _harbor_host

export APP_DENNY_HARBOR_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_HARBOR_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-better-auth")"
export APP_DENNY_HARBOR_SANDBOX="$(derive_entropy "app-${EXPORTS_APP_ID}-sandbox")"
# Harbor requires exactly 32 bytes encoded as Base64, shared by web and worker.
_harbor_key=$(derive_entropy "app-${EXPORTS_APP_ID}-encryption")
export APP_DENNY_HARBOR_KEY="$(if [ -n "$_harbor_key" ]; then printf '%s' "$_harbor_key" | openssl dgst -sha256 -binary | base64; fi)"
unset _harbor_key

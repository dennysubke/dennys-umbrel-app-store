# The mDNS name includes collision suffixes and matches the local HTTPS certificate.
_anchor_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ANCHOR_HOST="${_anchor_host:-${DEVICE_DOMAIN_NAME}}"
unset _anchor_host
export APP_DENNY_ANCHOR_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"

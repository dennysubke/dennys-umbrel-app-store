# Use the name on the local HTTPS certificate, including any Avahi collision suffix.
_lyftr_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_LYFTR_HOST="${_lyftr_host:-${DEVICE_DOMAIN_NAME}}"
unset _lyftr_host
# The session signing key must be independent of the visible invitation code.
export APP_DENNY_LYFTR_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-lyftr-session")"

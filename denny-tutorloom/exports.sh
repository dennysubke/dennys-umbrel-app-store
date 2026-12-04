# Use the actual mDNS name, including any suffix assigned by Avahi.
_tutorloom_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TUTORLOOM_HOST="${_tutorloom_host:-${DEVICE_DOMAIN_NAME}}"
export APP_DENNY_TUTORLOOM_DJANGO="$(derive_entropy "app-${EXPORTS_APP_ID}-django")"
unset _tutorloom_host

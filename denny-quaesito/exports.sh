# Use the mDNS name on the local TLS certificate, including any collision suffix.
_quaesito_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_QUAESITO_HOST="${_quaesito_host:-${DEVICE_DOMAIN_NAME}}"
unset _quaesito_host
# Preserve Nginx variables through Umbrel's template expansion.
export APP_DENNY_QUAESITO_DOLLAR='$'

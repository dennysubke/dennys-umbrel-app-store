# Use the actual mDNS name on the local HTTPS certificate, including any collision suffix.
_jellyswarrm_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_JELLYSWARRM_HOST="${_jellyswarrm_host:-${DEVICE_DOMAIN_NAME}}"
unset _jellyswarrm_host

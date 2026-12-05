# Avahi may append a suffix when another device already uses this mDNS name.
_puter_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PUTER_HOST="${_puter_mdns:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _puter_mdns

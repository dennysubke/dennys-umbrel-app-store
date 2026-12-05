# Avahi may add a suffix when another device already uses the configured hostname.
_joplin_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_JOPLIN_HOST="${_joplin_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _joplin_mdns

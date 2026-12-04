# Use the LAN certificate name even when Avahi adds a collision suffix.
_kanzo_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_KANZO_HOST="${_kanzo_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _kanzo_mdns

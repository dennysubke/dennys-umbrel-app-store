# Use the mDNS name on the LAN certificate, including any collision suffix.
_scrob_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SCROB_HOST="${_scrob_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _scrob_mdns

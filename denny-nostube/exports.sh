# Use the mDNS name on the Umbrel HTTPS certificate, including any collision suffix.
_nostube_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_NOSTUBE_HOST="${_nostube_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _nostube_mdns

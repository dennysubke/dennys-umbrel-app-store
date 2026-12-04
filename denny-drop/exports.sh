# Use the mDNS name on the LAN certificate, including any collision suffix.
_drop_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DROP_HOST="${_drop_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _drop_mdns

# Use the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_podcore_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PODCORE_HOST="${_podcore_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _podcore_mdns

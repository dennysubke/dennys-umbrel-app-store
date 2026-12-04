# Advertise the host covered by the Umbrel HTTPS certificate, including mDNS collision suffixes.
_collabora_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_COLLABORA_HOST="${_collabora_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _collabora_mdns

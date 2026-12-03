# Use the mDNS name on Umbrel's HTTPS certificate, including collision suffixes.
_openpost_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENPOST_HOST="${_openpost_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _openpost_mdns

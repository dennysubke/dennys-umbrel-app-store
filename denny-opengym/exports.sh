# Use the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_opengym_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENGYM_HOST="${_opengym_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _opengym_mdns

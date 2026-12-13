# Chatto checks the browser origin. Use the actual host on the LAN certificate.
_chatto_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_CHATTO_HOST="${_chatto_host:-${DEVICE_DOMAIN_NAME}}"
unset _chatto_host

# Use the actual mDNS name on the LAN certificate, including collision suffixes.
_boards_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_4GABOARDS_HOST="${_boards_host:-${DEVICE_DOMAIN_NAME}}"
unset _boards_host
export APP_DENNY_4GABOARDS_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"

# Use the mDNS name on the local TLS certificate, including any collision suffix.
_pocket_id_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_POCKET_ID_HOST="${_pocket_id_host:-${DEVICE_DOMAIN_NAME}}"
unset _pocket_id_host

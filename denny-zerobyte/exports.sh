# Avahi may have chosen a conflict suffix. Use that name for the Umbrel UI.
_zerobyte_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ZEROBYTE_HOST="${_zerobyte_fqdn:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _zerobyte_fqdn

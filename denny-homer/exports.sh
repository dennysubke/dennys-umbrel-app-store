# Avahi may have chosen a conflict suffix. Use that name for the Umbrel UI.
_homer_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HOMER_HOST="${_homer_fqdn:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _homer_fqdn
# Preserve the Lighttpd condition through Umbrel template rendering.
export APP_DENNY_HOMER_HTTP='$HTTP'

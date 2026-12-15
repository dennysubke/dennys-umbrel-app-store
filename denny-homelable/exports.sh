# Match the LAN certificate even if Avahi had to resolve a name collision.
_homelable_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HOMELABLE_HOST="${_homelable_name:-${DEVICE_DOMAIN_NAME}}"
unset _homelable_name

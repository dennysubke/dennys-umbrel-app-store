# Match the LAN certificate even if Avahi had to resolve a name collision.
_libre_closet_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_LIBRE_CLOSET_HOST="${_libre_closet_name:-${DEVICE_DOMAIN_NAME}}"
unset _libre_closet_name

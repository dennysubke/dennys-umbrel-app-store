# Use the local certificate name for links, including an Avahi collision suffix.
_ferret_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FERRET_HOST="${_ferret_host:-${DEVICE_DOMAIN_NAME}}"
unset _ferret_host

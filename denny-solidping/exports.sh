# Use the name on the local HTTPS certificate, including any Avahi collision suffix.
_solidping_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SOLIDPING_HOST="${_solidping_host:-${DEVICE_DOMAIN_NAME}}"
unset _solidping_host

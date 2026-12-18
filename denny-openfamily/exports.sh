# Use the local certificate name for links, including an Avahi collision suffix.
_openfamily_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENFAMILY_HOST="${_openfamily_host:-${DEVICE_DOMAIN_NAME}}"
unset _openfamily_host

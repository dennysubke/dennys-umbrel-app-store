# Use the local certificate name for links, including an Avahi collision suffix.
_contrack_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_CONTRACK_HOST="${_contrack_host:-${DEVICE_DOMAIN_NAME}}"
unset _contrack_host

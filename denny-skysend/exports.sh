# Use the local certificate name for links, including an Avahi collision suffix.
_skysend_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SKYSEND_HOST="${_skysend_host:-${DEVICE_DOMAIN_NAME}}"
unset _skysend_host

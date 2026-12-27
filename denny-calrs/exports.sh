# Use the local certificate name for links, including an Avahi collision suffix.
_calrs_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_CALRS_HOST="${_calrs_host:-${DEVICE_DOMAIN_NAME}}"
unset _calrs_host

_nexdiary_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_NEXDIARY_HOST="${_nexdiary_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _nexdiary_host

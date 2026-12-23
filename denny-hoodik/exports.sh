# Use the hostname on Umbrel's HTTPS certificate, including any Avahi suffix.
_hoodik_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HOODIK_HOST="${_hoodik_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _hoodik_host

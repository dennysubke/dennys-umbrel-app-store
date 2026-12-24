# Use Umbrel's LAN certificate name even if mDNS assigned a conflict suffix.
_kwant_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_KWANT_HOST="${_kwant_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _kwant_host

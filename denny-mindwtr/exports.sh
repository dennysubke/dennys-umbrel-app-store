# Use the hostname covered by Umbrel's LAN certificate, including mDNS suffixes.
_mindwtr_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MINDWTR_HOST="${_mindwtr_host:-${DEVICE_DOMAIN_NAME}}"
unset _mindwtr_host

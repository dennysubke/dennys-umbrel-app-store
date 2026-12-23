# Use the hostname on Umbrel's LAN certificate, including any mDNS suffix.
_kutt_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_KUTT_HOST="${_kutt_host:-${DEVICE_DOMAIN_NAME}}"
unset _kutt_host

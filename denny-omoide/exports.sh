# Use the hostname on Umbrel's LAN certificate, including any mDNS suffix.
_omoide_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OMOIDE_HOST="${_omoide_host:-${DEVICE_DOMAIN_NAME}}"
unset _omoide_host

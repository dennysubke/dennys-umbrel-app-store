# Use the host covered by the LAN certificate, including an Avahi collision suffix.
_tinystrike_lan=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TINYSTRIKE_HOST="${_tinystrike_lan:-${DEVICE_DOMAIN_NAME}}"
unset _tinystrike_lan

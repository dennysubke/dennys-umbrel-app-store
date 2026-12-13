# Use the host covered by the LAN certificate, including an Avahi collision suffix.
_oi_lan=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENINVENTO_HOST="${_oi_lan:-${DEVICE_DOMAIN_NAME}}"
unset _oi_lan

export APP_DENNY_OPENINVENTO_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-django")"

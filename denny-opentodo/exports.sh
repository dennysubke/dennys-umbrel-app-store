# Use the mDNS name on Umbrel's HTTPS certificate, including any Avahi collision suffix.
_opentodo_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPENTODO_HOST="${_opentodo_host:-${DEVICE_DOMAIN_NAME}}"
unset _opentodo_host

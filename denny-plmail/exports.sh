# Use the mDNS name on the Umbrel HTTPS certificate, including collision suffixes.
_plmail_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PLMAIL_HOST="${_plmail_host:-${DEVICE_DOMAIN_NAME}}"
unset _plmail_host

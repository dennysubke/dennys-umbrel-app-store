# Use the mDNS name covered by this Umbrel's LAN certificate, including collision suffixes.
_euro_office_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_EURO_OFFICE_HOST="${_euro_office_host:-${DEVICE_DOMAIN_NAME}}"
unset _euro_office_host

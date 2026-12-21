# The mDNS name can have a suffix if another device uses the same hostname.
_vv_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_VOUCHERVAULT_HOST="${_vv_host:-${DEVICE_DOMAIN_NAME}}"
unset _vv_host

export APP_DENNY_VOUCHERVAULT_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-django")"
export APP_DENNY_VOUCHERVAULT_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"

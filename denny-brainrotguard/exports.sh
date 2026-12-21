# The mDNS name can have a suffix if another device uses the same hostname.
_brainrotguard_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_BRAINROTGUARD_HOST="${_brainrotguard_host:-${DEVICE_DOMAIN_NAME}}"
unset _brainrotguard_host

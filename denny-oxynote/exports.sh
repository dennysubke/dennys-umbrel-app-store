# The HTTPS certificate uses Avahi's actual name, including any collision suffix.
_oxynote_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OXYNOTE_HOST="${_oxynote_host:-${DEVICE_DOMAIN_NAME}}"
unset _oxynote_host

# Use the hostname on the Umbrel HTTPS certificate, including any Avahi suffix.
_materialious_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MATERIALIOUS_HOST="${_materialious_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _materialious_host

# Use the mDNS name on the local TLS certificate, including Avahi conflict suffixes.
_apprise_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_APPRISE_HOST="${_apprise_name:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _apprise_name

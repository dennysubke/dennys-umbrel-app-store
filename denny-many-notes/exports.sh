# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_many_notes_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MANY_NOTES_HOST="${_many_notes_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _many_notes_host

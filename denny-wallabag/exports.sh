# Use the mDNS name covered by Umbrel's LAN certificate, including collision suffixes.
_wallabag_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_WALLABAG_HOST="${_wallabag_host:-${DEVICE_DOMAIN_NAME}}"
unset _wallabag_host
export APP_DENNY_WALLABAG_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-symfony")"

# Use the actual LAN certificate name, including any mDNS conflict suffix.
_libredesk_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_LIBREDESK_HOST="${_libredesk_host:-${DEVICE_DOMAIN_NAME}}"
unset _libredesk_host

export APP_DENNY_LIBREDESK_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_LIBREDESK_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
# LibreDesk expects a stable key of exactly 32 characters.
export APP_DENNY_LIBREDESK_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption" | cut -c1-32)"

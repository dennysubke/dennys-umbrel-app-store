export APP_DENNY_LISTMONK_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
export APP_DENNY_LISTMONK_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-db")"

# Match the name on the LAN certificate, including a possible Avahi suffix.
_listmonk_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_LISTMONK_HOST="${_listmonk_host:-${DEVICE_DOMAIN_NAME}}"
unset _listmonk_host

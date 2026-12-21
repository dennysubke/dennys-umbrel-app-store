# Use the hostname covered by Umbrel's LAN certificate, including mDNS suffixes.
_eventletter_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_EVENTLETTER_HOST="${_eventletter_host:-${DEVICE_DOMAIN_NAME}}"
unset _eventletter_host
export APP_DENNY_EVENTLETTER_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_EVENTLETTER_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_EVENTLETTER_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-secret")"

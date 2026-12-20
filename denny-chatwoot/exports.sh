# Use the actual hostname on Umbrel's LAN certificate, including any Avahi suffix.
_chatwoot_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_CHATWOOT_HOST="${_chatwoot_host:-${DEVICE_DOMAIN_NAME}}"
unset _chatwoot_host

export APP_DENNY_CHATWOOT_POSTGRES="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_CHATWOOT_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_CHATWOOT_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-secret-key-base")"
export APP_DENNY_CHATWOOT_PRIMARY="$(derive_entropy "app-${EXPORTS_APP_ID}-active-record-primary")"
export APP_DENNY_CHATWOOT_DETERMINISTIC="$(derive_entropy "app-${EXPORTS_APP_ID}-active-record-deterministic")"
export APP_DENNY_CHATWOOT_SALT="$(derive_entropy "app-${EXPORTS_APP_ID}-active-record-salt")"

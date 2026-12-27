# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_investbrain_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_INVESTBRAIN_HOST="${_investbrain_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _investbrain_host
export APP_DENNY_INVESTBRAIN_PG_ADMIN="$(derive_entropy "denny-investbrain-pg-admin")"
export APP_DENNY_INVESTBRAIN_DB_PASSWORD="$(derive_entropy "app-denny-investbrain-seed-database")"
export APP_DENNY_INVESTBRAIN_INVESTBRAIN_KEY_HEX="$(derive_entropy "app-denny-investbrain-seed-application")"

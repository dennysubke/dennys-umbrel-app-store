# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_healthlog_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HEALTHLOG_HOST="${_healthlog_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _healthlog_host
export APP_DENNY_HEALTHLOG_DATABASE="$(derive_entropy "denny-healthlog-database")"
export APP_DENNY_HEALTHLOG_ENCRYPTION_KEY="$(derive_entropy "app-denny-healthlog-seed-records")"
export APP_DENNY_HEALTHLOG_API_TOKEN_HMAC_KEY="$(derive_entropy "app-denny-healthlog-seed-api-tokens")"
export APP_DENNY_HEALTHLOG_BACKUP_ENCRYPTION_KEY="$(derive_entropy "app-denny-healthlog-seed-database-backups")"

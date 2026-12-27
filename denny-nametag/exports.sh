# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_nametag_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_NAMETAG_HOST="${_nametag_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _nametag_host
export APP_DENNY_NAMETAG_PG_ADMIN="$(derive_entropy "denny-nametag-pg-admin")"
export APP_DENNY_NAMETAG_DB_PASSWORD="$(derive_entropy "app-denny-nametag-seed-db-password")"
export APP_DENNY_NAMETAG_NEXTAUTH_SECRET="$(derive_entropy "app-denny-nametag-seed-sessions")"
export APP_DENNY_NAMETAG_CRON_SECRET="$(derive_entropy "app-denny-nametag-seed-scheduled-jobs")"

# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_gathio_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_GATHIO_HOST="${_gathio_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _gathio_host
export APP_DENNY_GATHIO_DB_PASSWORD="$(derive_entropy "app-denny-gathio-seed-db-password")"
export APP_DENNY_GATHIO_ROOT_PASSWORD="$(derive_entropy "app-denny-gathio-seed-root-password")"

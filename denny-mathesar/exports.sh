# Match Umbrel's LAN certificate, including a suffix if the mDNS name is taken.
_mathesar_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MATHESAR_HOST="${_mathesar_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _mathesar_host
export APP_DENNY_MATHESAR_POSTGRES_PASSWORD="$(derive_entropy "app-denny-mathesar-seed-postgres")"
export APP_DENNY_MATHESAR_SECRET_KEY="$(derive_entropy "app-denny-mathesar-seed-django")"

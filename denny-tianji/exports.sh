_tianji_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TIANJI_HOST="${_tianji_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _tianji_host
export APP_DENNY_TIANJI_DB="$(derive_entropy "app-denny-tianji-seed-postgres")"
export APP_DENNY_TIANJI_JWT_SECRET="$(derive_entropy "app-denny-tianji-seed-jwt")"
export APP_DENNY_TIANJI_AUTH_SECRET="$(derive_entropy "app-denny-tianji-seed-auth")"

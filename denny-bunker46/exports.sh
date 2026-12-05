export APP_BUNKER46_REVISION=36a3386b12b306016a07dfc1a44fbeb1e2be0cb1
# Keep the original package's derivation labels so existing keys remain readable.
_bunker46_seed="env-app-${EXPORTS_APP_ID}-seed"
export APP_BUNKER46_DB_PASSWORD="$(derive_entropy "${_bunker46_seed}-DB_PASSWORD" | cut -c1-32)"
export APP_BUNKER46_JWT_SECRET="$(derive_entropy "${_bunker46_seed}-JWT_SECRET")"
export APP_BUNKER46_JWT_REFRESH_SECRET="$(derive_entropy "${_bunker46_seed}-JWT_REFRESH_SECRET")"
export APP_BUNKER46_ENCRYPTION_KEY="$(derive_entropy "${_bunker46_seed}-ENCRYPTION_KEY")"
# Avahi may append a suffix when another device already uses the hostname.
_bunker46_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_BUNKER46_HOST="${_bunker46_host:-${DEVICE_DOMAIN_NAME}}"
unset _bunker46_seed _bunker46_host

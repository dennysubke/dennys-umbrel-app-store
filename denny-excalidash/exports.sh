# The HTTPS origin must match the LAN certificate, including any mDNS suffix.
_excalidash_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_EXCALIDASH_HOST="${_excalidash_host:-${DEVICE_DOMAIN_NAME}}"
unset _excalidash_host

export APP_DENNY_EXCALIDASH_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-jwt")"
export APP_DENNY_EXCALIDASH_CSRF="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-csrf")"
export APP_DENNY_EXCALIDASH_PEPPER="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-api-keys")"

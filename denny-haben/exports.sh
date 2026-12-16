# The origin is also the relying party for passkeys. Include Avahi's collision suffix.
_haben_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_HABEN_HOST="${_haben_host:-${DEVICE_DOMAIN_NAME}}"
unset _haben_host

# Keep database, authentication, document and backup credentials independent.
export APP_DENNY_HABEN_OWNER="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-owner")"
export APP_DENNY_HABEN_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-app")"
export APP_DENNY_HABEN_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-auth")"
export APP_DENNY_HABEN_RESTIC="$(derive_entropy "app-${EXPORTS_APP_ID}-restic")"
# Haben expects exactly 32 bytes encoded as base64.
_haben_key=$(derive_entropy "app-${EXPORTS_APP_ID}-encryption")
export APP_DENNY_HABEN_KEY="$(if [ -n "$_haben_key" ]; then printf '%s' "$_haben_key" | openssl dgst -sha256 -binary | base64; fi)"
unset _haben_key

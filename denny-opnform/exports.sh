# Use the same LAN name as Umbrel's HTTPS certificate, including Avahi suffixes.
_opnform_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_OPNFORM_HOST="${_opnform_host:-${DEVICE_DOMAIN_NAME}}"
unset _opnform_host

# Laravel expects exactly 32 bytes after decoding the application key.
export APP_DENNY_OPNFORM_KEY="base64:$(derive_entropy "app-${EXPORTS_APP_ID}-laravel" | openssl dgst -sha256 -binary | openssl base64 -A)"
export APP_DENNY_OPNFORM_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
export APP_DENNY_OPNFORM_FRONT="$(derive_entropy "app-${EXPORTS_APP_ID}-frontend")"
export APP_DENNY_OPNFORM_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"

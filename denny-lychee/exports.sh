# Use the hostname on Umbrel's LAN certificate, including any Avahi collision suffix.
_lychee_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_LYCHEE_HOST="${_lychee_host:-${DEVICE_DOMAIN_NAME}}"
unset _lychee_host

# The application key must stay stable across upgrades and restores.
_lychee_key=$(derive_entropy "app-${EXPORTS_APP_ID}-laravel")
export APP_DENNY_LYCHEE_KEY="$(if [ -n "$_lychee_key" ]; then printf '%s' "$_lychee_key" | openssl dgst -sha256 -binary | base64; fi)"
unset _lychee_key
export APP_DENNY_LYCHEE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_LYCHEE_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mariadb-root")"

# Use the hostname on Umbrel's LAN certificate, including any Avahi collision suffix.
_snipe_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_SNIPE_IT_HOST="${_snipe_host:-${DEVICE_DOMAIN_NAME}}"
unset _snipe_host

# The application key must stay stable across upgrades and restores.
_snipe_key=$(derive_entropy "app-${EXPORTS_APP_ID}-laravel")
export APP_DENNY_SNIPE_IT_KEY="$(if [ -n "$_snipe_key" ]; then printf '%s' "$_snipe_key" | openssl dgst -sha256 -binary | base64; fi)"
unset _snipe_key
export APP_DENNY_SNIPE_IT_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_SNIPE_IT_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mariadb-root")"

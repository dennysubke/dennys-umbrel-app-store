# Use the hostname on Umbrel's LAN certificate, including any Avahi collision suffix.
_pricebuddy_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_PRICEBUDDY_HOST="${_pricebuddy_host:-${DEVICE_DOMAIN_NAME}}"
unset _pricebuddy_host

# The application key must stay stable across upgrades and restores.
_pricebuddy_key=$(derive_entropy "app-${EXPORTS_APP_ID}-laravel")
export APP_DENNY_PRICEBUDDY_KEY="$(if [ -n "$_pricebuddy_key" ]; then printf '%s' "$_pricebuddy_key" | openssl dgst -sha256 -binary | base64; fi)"
unset _pricebuddy_key
export APP_DENNY_PRICEBUDDY_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_PRICEBUDDY_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql-root")"

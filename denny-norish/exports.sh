# Use the live mDNS name, including any collision suffix on a shared LAN.
_norish_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_NORISH_HOST="${_norish_host:-${DEVICE_DOMAIN_NAME}}"
unset _norish_host

export APP_DENNY_NORISH_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_NORISH_VALKEY_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-valkey")"
export APP_DENNY_NORISH_OBSCURA_TOKEN="$(derive_entropy "app-${EXPORTS_APP_ID}-obscura")"

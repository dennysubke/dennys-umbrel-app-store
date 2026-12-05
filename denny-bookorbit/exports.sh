# Use the mDNS name on the Umbrel HTTPS certificate, including any collision suffix.
_bookorbit_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_BOOKORBIT_HOST="${_bookorbit_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _bookorbit_mdns

export APP_BOOKORBIT_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_BOOKORBIT_EMAIL_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-email")"
export APP_BOOKORBIT_MIGRATION_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-migration")"
export APP_BOOKORBIT_REQUEST_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-requests")"
export APP_BOOKORBIT_AI_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-ai")"

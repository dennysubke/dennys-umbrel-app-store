# Match the hostname on the Umbrel HTTPS certificate after mDNS name conflicts.
_excaliself_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_EXCALISELF_HOST="${_excaliself_host:-${DEVICE_DOMAIN_NAME}}"
unset _excaliself_host

export APP_DENNY_EXCALISELF_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_EXCALISELF_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
export APP_DENNY_EXCALISELF_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-app")"

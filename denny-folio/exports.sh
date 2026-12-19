# Use the hostname on the Umbrel HTTPS certificate, including any Avahi suffix.
_folio_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FOLIO_HOST="${_folio_host:-${DEVICE_DOMAIN_NAME}}"
unset _folio_host

export APP_DENNY_FOLIO_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_FOLIO_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-folio-secret")"

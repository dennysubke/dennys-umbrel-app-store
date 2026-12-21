# Use the FQDN on the Umbrel HTTPS certificate, including an Avahi suffix.
_geopulse_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_GEOPULSE_HOST="${_geopulse_host:-${DEVICE_DOMAIN_NAME}}"
unset _geopulse_host

export APP_DENNY_GEOPULSE_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_GEOPULSE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-user")"

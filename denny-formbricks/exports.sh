# Use the hostname covered by Umbrel's LAN certificate, including Avahi conflicts.
_formbricks_name=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FORMBRICKS_HOST="${_formbricks_name:-${DEVICE_DOMAIN_NAME}}"
unset _formbricks_name

# Derive stable, independent keys for each purpose from Umbrel's installation secret.
export APP_DENNY_FORMBRICKS_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_FORMBRICKS_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_FORMBRICKS_SPICE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-spice-db")"
export APP_DENNY_FORMBRICKS_SPICE_TOKEN="$(derive_entropy "app-${EXPORTS_APP_ID}-spice-token")"
export APP_DENNY_FORMBRICKS_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-auth")"
export APP_DENNY_FORMBRICKS_ENCRYPTION="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption" | cut -c1-64)"
export APP_DENNY_FORMBRICKS_CRON="$(derive_entropy "app-${EXPORTS_APP_ID}-cron")"
export APP_DENNY_FORMBRICKS_CUBE="$(derive_entropy "app-${EXPORTS_APP_ID}-cube")"
export APP_DENNY_FORMBRICKS_HUB="$(derive_entropy "app-${EXPORTS_APP_ID}-hub")"
export APP_DENNY_FORMBRICKS_STORAGE_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-storage-admin" | cut -c1-40)"
export APP_DENNY_FORMBRICKS_STORAGE="$(derive_entropy "app-${EXPORTS_APP_ID}-storage" | cut -c1-40)"

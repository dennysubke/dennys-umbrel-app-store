# The name on Umbrel's LAN certificate can include an Avahi collision suffix.
_itsaplan_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_ITSAPLAN_HOST="${_itsaplan_host:-${DEVICE_DOMAIN_NAME}}"
unset _itsaplan_host

# Keep these labels stable across updates and restores.
export APP_DENNY_ITSAPLAN_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-postgres-admin")"
export APP_DENNY_ITSAPLAN_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-postgres-password")"
export APP_DENNY_ITSAPLAN_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-session")"
export APP_DENNY_ITSAPLAN_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-encryption")"
export APP_DENNY_ITSAPLAN_S3_ID="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-s3-id" | cut -c1-20)"
export APP_DENNY_ITSAPLAN_S3_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-s3-secret" | cut -c1-40)"

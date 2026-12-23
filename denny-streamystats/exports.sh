# Give each service a stable, purpose-specific secret on this Umbrel.
export APP_DENNY_STREAMYSTATS_POSTGRES="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-postgres")"
export APP_DENNY_STREAMYSTATS_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-database")"
export APP_DENNY_STREAMYSTATS_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-session")"
export APP_DENNY_STREAMYSTATS_INTERNAL="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-internal")"
export APP_DENNY_STREAMYSTATS_ACTIONS="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-actions" | openssl dgst -sha256 -binary | openssl base64 -A)"

# Keep links to a local Jellyfin usable by both the browser and the containers.
_streamystats_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_STREAMYSTATS_HOST="${_streamystats_host:-${DEVICE_DOMAIN_NAME}}"
unset _streamystats_host

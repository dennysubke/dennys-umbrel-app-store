# Use the same LAN name as Umbrel's certificate, including any Avahi suffix.
_workout_cool_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_WORKOUT_COOL_HOST="${_workout_cool_host:-${DEVICE_DOMAIN_NAME}}"
unset _workout_cool_host

export APP_DENNY_WORKOUT_COOL_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_WORKOUT_COOL_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-user")"
export APP_DENNY_WORKOUT_COOL_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"

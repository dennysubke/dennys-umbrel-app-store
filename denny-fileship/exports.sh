# Fileship accepts up to 48 characters at login. Use a separate 128-bit credential.
export APP_DENNY_FILESHIP_INITIAL_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-initial-admin" | cut -c1-32)"

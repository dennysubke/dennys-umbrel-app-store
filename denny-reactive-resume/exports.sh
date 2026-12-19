# Match the hostname on Umbrel's HTTPS certificate, including any Avahi suffix.
_resume_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_REACTIVE_RESUME_HOST="${_resume_host:-${DEVICE_DOMAIN_NAME}}"
unset _resume_host

export APP_DENNY_REACTIVE_RESUME_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_REACTIVE_RESUME_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-auth")"
export APP_DENNY_REACTIVE_RESUME_ENCRYPTION="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption")"

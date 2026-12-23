# Use the host on Umbrel's LAN certificate, including any mDNS collision suffix.
_tymeslot_fqdn=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_TYMESLOT_HOST="${_tymeslot_fqdn:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _tymeslot_fqdn

# OAuth redirects for Google Calendar and Outlook use independent state keys.
export APP_TYMESLOT_GOOGLE_STATE="$(derive_entropy "${app_entropy_identifier}-google-state")"
export APP_TYMESLOT_OUTLOOK_STATE="$(derive_entropy "${app_entropy_identifier}-outlook-state")"

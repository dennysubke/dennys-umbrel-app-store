# Resolve the local Umbrel name inside the app, including any Avahi suffix.
_maintainerr_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MAINTAINERR_HOST="${_maintainerr_host:-${DEVICE_DOMAIN_NAME:-umbrel.local}}"
unset _maintainerr_host

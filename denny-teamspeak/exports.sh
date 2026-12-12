# The Docker Official Image only ships for x86-64. Select a pinned Box64
# runtime on ARM hosts without installing binfmt handlers on umbrelOS.
case "$(uname -m)" in
  x86_64|amd64)
    export APP_DENNY_TEAMSPEAK_IMAGE='teamspeak:3.13.9@sha256:88335936d0969ffb7182c292f72319167db3722770a8db0c175b4e6fb8bc03ad'
    ;;
  aarch64|arm64)
    export APP_DENNY_TEAMSPEAK_IMAGE='ramius86/ts3server-arm64:3.13.9@sha256:3bb3ae0209e332d9124b030e3f7d810122fd8584b81b2ae26342794a7ffc8110'
    ;;
  *) echo 'TeamSpeak requires AMD64 or ARM64.' >&2; return 1 ;;
esac
export APP_DENNY_TEAMSPEAK_QUERY="$(derive_entropy "app-${EXPORTS_APP_ID}-serverquery" | cut -c1-28)"
_ts_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TEAMSPEAK_HOST="${_ts_host:-${DEVICE_DOMAIN_NAME}}"
unset _ts_host

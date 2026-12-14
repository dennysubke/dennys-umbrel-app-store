#!/bin/sh
set -eu
umask 077
profile=/config/Wasabi
mkdir -p "$profile"
chmod 700 "$profile"
tmp=
trap 'rm -f "$tmp"' EXIT

# Startup flags would make the whole Settings screen read-only in Wasabi.
# Seed a fresh mainnet profile with unique, disabled RPC credentials.
if [ ! -e "$profile/Config.json" ]; then
    tmp=$(mktemp "$profile/.startup.XXXXXX")
    jq --arg user "$(openssl rand -hex 12)" --arg password "$(openssl rand -hex 32)" \
        '.JsonRpcUser = $user | .JsonRpcPassword = $password' /etc/wasabi/mainnet.json > "$tmp"
    mv "$tmp" "$profile/Config.json"
fi

# Retain node credentials, Tor preferences and all other user settings.
# Fail closed on malformed data instead of letting Wasabi reset the profile.
for config in "$profile"/Config.json "$profile"/Config.*.json; do
    [ -f "$config" ] || continue
    tmp=$(mktemp "$profile/.startup.XXXXXX")
    jq -e 'select(type == "object" and .ConfigVersion == 4)
        | .DownloadNewVersion = false | .EnableGpu = false
        | .JsonRpcServerEnabled = false | .TerminateTorOnExit = true' "$config" > "$tmp"
    mv "$tmp" "$config"
done
trap - EXIT
# Wasabi writes its own private log. Keep wallet activity out of Docker logs.
exec /opt/wasabi/wassabee --datadir="$profile" >"$profile/console.log" 2>&1

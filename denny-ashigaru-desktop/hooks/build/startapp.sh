#!/bin/sh
set -eu
umask 077
profile=/config/Ashigaru
mkdir -p "$profile"
chmod 700 "$profile"
if [ ! -e "$profile/config" ]; then
    # Install first-run preferences atomically. Leave later user choices intact.
    tmp=$(mktemp "$profile/.first-run.XXXXXX")
    trap 'rm -f "$tmp"' EXIT
    cat /etc/ashigaru/config.json > "$tmp"
    mv "$tmp" "$profile/config"
    trap - EXIT
fi
# Do not silently fall back to a new profile if a previous write was interrupted.
if ! jq -e -s 'length == 1 and (.[0] | type == "object" and (.mode == "ONLINE" or .mode == "OFFLINE"))' "$profile/config" >/dev/null 2>&1; then
    echo "Ashigaru settings are unreadable. Stop the app and restore the config from backup." >&2
    exit 1
fi
chmod 600 "$profile/config"
export JAVA_TOOL_OPTIONS="-Duser.home=/config -XX:-CreateCoredumpOnCrash -XX:ErrorFile=/dev/null -Dprism.order=sw -XX:+DisableAttachMechanism -XX:-UsePerfData"
exec /opt/ashigaru/bin/Ashigaru --dir "$profile"

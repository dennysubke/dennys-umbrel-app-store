#!/bin/bash
set -euo pipefail
umask 077
cd /app
mkdir -p "$HOME" "$ASPNETCORE_TEMP"
settings="$LANCOMMANDER_DATA_DIR/Settings.yml"
if [[ ! -e "$settings" ]]; then
  # The upstream container's optional Wine and SteamCMD installer requires root.
  # The base .NET server only needs its data directory.
  tmp=$(mktemp "$settings.XXXXXX")
  trap 'rm -f -- "$tmp"' EXIT
  secret=$(od -An -N32 -tx1 /dev/urandom | tr -d '[:space:]')
  [[ ${#secret} == 64 ]]
  cat > "$tmp" <<YAML
Server:
  Database:
    Provider: SQLite
    ConnectionString: "Data Source=/app/Data/LANCommander.db;Cache=Shared"
  Authentication:
    TokenSecret: "$secret"
    AllowRegistration: false
    HttpCookiePolicy:
      Secure: Always
      SameSite: Lax
  Beacon:
    Enabled: false
  Archives:
    AllowInsecureDownloads: false
YAML
  mv -n "$tmp" "$settings"
  trap - EXIT
fi
if [[ ! -s "$settings" ]]; then
  echo 'Settings.yml is empty. Restore the settings from your backup.' >&2
  exit 1
fi
exec dotnet LANCommander.Server.dll --docker

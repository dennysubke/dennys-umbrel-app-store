#!/usr/bin/env bash
set -euo pipefail
repo=$(pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
chmod 755 "$work"
export UMBREL_ROOT="$work/umbrel"
install -d -o 1000 -g 1000 "$UMBREL_ROOT/home" "$UMBREL_ROOT/home/Downloads" "$UMBREL_ROOT/home/Documents"
for app in bitplay blackcandy booklore decypharr emby kavita papra readur swingmusic; do
  export APP_DATA_DIR="$UMBREL_ROOT/app-data/denny-$app"
  install -d -o 1000 -g 1000 "$APP_DATA_DIR/data"
  if [[ $app == decypharr ]]; then
    install -d -o 1000 -g 1000 "$APP_DATA_DIR/data/configs"
    config="$APP_DATA_DIR/data/configs/config.json"
    jq '.qbittorrent.download_folder="${UMBREL_ROOT}/data/storage/downloads" | .custom="keep"' \
      "$repo/denny-decypharr/data/configs/config.json" > "$config"
  fi
  hook="$repo/denny-$app/hooks/pre-start"
  "$hook"
  "$hook"
  if [[ $app == decypharr ]]; then
    jq -e '.qbittorrent.download_folder == "/downloads" and .custom == "keep"' "$config" >/dev/null
    jq '.qbittorrent.download_folder="/mnt/my downloads"' "$config" > "$config.custom"
    mv "$config.custom" "$config"
    before=$(sha256sum "$config")
    "$hook"
    test "$before" = "$(sha256sum "$config")"
  fi
done
for dir in Books Music Downloads/BitPlay Downloads/Decypharr Documents/Papra Documents/Readur; do
  test "$(stat -c %u:%g "$UMBREL_ROOT/home/$dir")" = "1000:1000"
  setpriv --reuid=1000 --regid=1000 --clear-groups touch "$UMBREL_ROOT/home/$dir/example"
done

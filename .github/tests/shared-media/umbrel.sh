#!/usr/bin/env bash
# Install the original BitPlay package, adopt the same-version update and change its folder in Umbrel.
set -euo pipefail
app=denny-bitplay
container=denny-bitplay_web_1
root=/home/umbrel/umbrel
host() { docker exec shared-media-host "$@"; }
umbrel() { host umbreld client "$@"; }
fixture="$RUNNER_TEMP/shared-media-store"
repository="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repository"
baseline=4b22e12bf26e7f6485da852025d9c6b32d23e3d7
git fetch --quiet --depth 1 origin "$baseline"
git archive "$baseline" "$app" umbrel-app-store.yml | tar -xf - -C "$repository"
git -C "$repository" init -q --initial-branch=main
publish_fixture() {
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}
publish_fixture "Original BitPlay package"
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 >/dev/null
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..120}; do
  if [[ -s "$fixture/url" ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password 'disposable-test-password' >/dev/null
store_url=$(cat "$fixture/url")
umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
umbrel apps.install.mutate --appId "$app"
host docker exec "$container" sh -ec 'mkdir -p /app/torrent-data && echo original > /app/torrent-data/sample.mp4'
cp -a "$app/." "$repository/$app/"
mkdir -p "$repository/scripts"
cp -a scripts/adopt-shared-folders "$repository/scripts/"
publish_fixture "Shared folders at the original version"
# Re-add the disposable fixture store to trigger its normal pull immediately.
umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
helper=$(host find "$root/app-stores" -name adopt-shared-folders -type f | head -1)
test -n "$helper"
# The test owner runs in a non-interactive terminal.
host sh -ec 'printf "umbrel ALL=(root) NOPASSWD: %s, %s\n" "$(command -v docker)" "$(command -v umbreld)" >/etc/sudoers.d/shared-media-ci; chmod 0440 /etc/sudoers.d/shared-media-ci'
docker exec --user umbrel shared-media-host bash "$helper" "$app"
test "$(host cat "$root/home/Downloads/BitPlay/sample.mp4")" = original
test "$(host docker exec "$container" cat /app/torrent-data/sample.mp4)" = original

# Change the source through the same settings API as the dashboard.
umbrel files.createDirectory.mutate --path '/Home/Other downloads' >/dev/null
umbrel files.createDirectory.mutate --path '/Home/Other downloads/selected' >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"torrent-data","sourcePath":"/Home/Other downloads"}]' >/dev/null
# Applying app settings schedules a restart after the API returns.
for attempt in {1..60}; do
  if host docker exec "$container" test -d /app/torrent-data/selected 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "$container" test -d /app/torrent-data/selected
host docker exec "$container" sh -ec 'echo new > /app/torrent-data/second.mp4'
test "$(host cat "$root/home/Other downloads/second.mp4")" = new
test "$(host cat "$root/home/Downloads/BitPlay/sample.mp4")" = original
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
test "$(host docker exec "$container" cat /app/torrent-data/second.mp4)" = new

#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Fireshare check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-fireshare
container=${app}_web_1
fixture="$RUNNER_TEMP/fireshare"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec fireshare-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec fireshare-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18490([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-fireshare/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Fireshare'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18490 and .credentials.username == "admin" and (.credentials.password | length >= 32)' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n fireshare-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
wait_ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       curl -fsS --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "https://$domain:18490/api/health" |
       jq -e '.status == "ok"' >/dev/null; then return; fi
    sleep 3
  done
  return 1
}
wait_ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-fireshare_fireshare"]) and
  ([.Mounts[] | select(.RW) | .Destination] | sort == ["/data","/images","/processed","/videos"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$"))' >/dev/null
test "$(web id -u appuser)" = 1000
web test -s /data/.secret_key
key=$(web sha256sum /data/.secret_key)
web ffmpeg -v error -f lavfi -i testsrc2=size=320x180:rate=24 -t 4 -c:v libx264 -threads 1 -pix_fmt yuv420p -movflags +faststart -y /tmp/clip.mp4
web cat /tmp/clip.mp4 > "$fixture/clip.mp4"
web python3 -c 'from PIL import Image; import sys; Image.new("RGB",(96,64),"teal").save(sys.stdout.buffer,"PNG")' > "$fixture/coast.png"
python3 -u .github/tests/fireshare/browser.py "$domain" "$fixture" upload
for folder in Clips Photos; do
  umbrel files.createDirectory.mutate --path "/Home/$folder" >/dev/null
done
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"video-library","sourcePath":"/Home/Clips"},{"id":"photo-library","sourcePath":"/Home/Photos"}]' \
  --environment '[{"name":"STORAGE_LIMIT_GB","value":"5"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
host docker inspect "$container" | jq -e '.[0] |
  ([.Mounts[] | select(.RW == false) | .Destination] | index("/videos/Library") != null and index("/images/Library") != null)' >/dev/null
test "$(web printenv STORAGE_LIMIT_GB)" = 5
test "$(web sha256sum /data/.secret_key)" = "$key"
python3 -u .github/tests/fireshare/browser.py "$domain" "$fixture" reopen
echo "Verified Fireshare on $arch"

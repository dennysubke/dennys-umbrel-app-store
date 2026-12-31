#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "inventree check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-inventree
fixture="$RUNNER_TEMP/inventree"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec inventree-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec inventree-host umbreld client "$@"; }


version=$(awk -F'"' '/^version:/ {print $2}' "$app/umbrel-app.yml")
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install inventree'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' inventree-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name inventree-repo --network container:inventree-host \
  --user "$(id -u):$(id -g)" --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$fixture/repositories:/fixture/repositories:ro" -v "$fixture/node_modules:/fixture/node_modules:ro" \
  -v "$fixture/url:/fixture/url" -v "$PWD/.github/tests/putzonaut/umbrel-git-server.cjs:/server.cjs:ro" \
  node:26.13.1-bookworm@sha256:893ea48106e988a5f91e69629d6472600daa9d0494adf7db87eb0b886ce82255 \
  node /server.cjs /fixture
# Only inspect the empty, disposable test host. Never dump a configured host's logs.
boot_errors() {
  host journalctl -u umbrel --no-pager -o cat -n 180 |
    grep -Ei 'error|exception|denied|cannot|failed to|unsupported|not found|refused|already in use|^ *at ' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -32 | cut -c1-220 || true
}
wait_for_umbrel() {
  local deadline=$((SECONDS + $1))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null "http://$host_ip/" 2>/dev/null &&
       timeout 12 docker exec inventree-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel 85; then
  echo 'The empty test host is still unavailable. Checking services before a restart.'
  host systemctl is-active docker umbrel avahi-daemon || true
  host systemctl show umbrel -p NRestarts -p ExecMainStatus || true
  boot_errors
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel 45; then
    host systemctl --failed --no-pager || true
    boot_errors
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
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
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    host docker ps -a --format '{{.Names}} {{.Status}}' || true
    # Report the failing stage without disclosing any generated credentials.
    host docker logs "${app}_server_1" --tail 100 2>&1 |
      grep -Ei 'error|exception|denied|cannot|failed|not found|refused|invalid|traceback|no idea|no such|migrations|static files|cleaning old' |
      grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
      sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -22 | cut -c1-220 || true
    grep -Ei 'error|cannot|failed|unsupported|invalid|unhealthy' "$fixture/install.log" | grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -10 | cut -c1-220 || true
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 8497' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n inventree-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

wait_for_service() {
  local name=$1
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  host docker logs "$name" --tail 60 2>&1 | grep -Ei 'error|exception|denied|cannot|failed|unrecognized|not found|refused|invalid|traceback' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -12 | cut -c1-220 || true
  return 1
}

for phase in install restart; do
  echo "Checking $phase on InvenTree $version ($arch)"
  initial=$(umbrel apps.list.query | jq -er --arg id "$app" --arg v "$version" '
    .[] | select(.id == $id and .version == $v and .appProxyAuth.enabled)
        | .credentials | select(.defaultUsername == "admin")
        | .defaultPassword | select(length >= 12)')
  echo "::add-mask::$initial"
  for service in db cache server worker web; do
    container="${app}_${service}_1"
    wait_for_service "$container"
    host docker inspect "$container" | jq -e '.[0].HostConfig | (.Privileged | not) and (.PortBindings | length == 0)' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  test "$(host docker exec "${app}_web_1" id -u)" = 1000
  host docker inspect "${app}_web_1" | jq -e '.[0].Mounts | any(
    .Destination == "/srv/media" and .RW == false
  )' >/dev/null
  if [[ $phase == install ]]; then
    host docker exec "${app}_server_1" sh -ec 'echo protected > "$INVENTREE_MEDIA_ROOT/umbrel-check.txt"'
  fi
  # Verify that InvenTree's profile signal ran on the disposable host.
  host docker exec "${app}_server_1" python3 /home/inventree/src/backend/InvenTree/manage.py shell -v 0 -c '
import os
from django.contrib.auth import get_user_model
from common.models import InvenTreeSetting
assert InvenTreeSetting.objects.filter(key="LOGIN_ENFORCE_MFA").exists()
admin = get_user_model().objects.get(username="admin", is_superuser=True, is_active=True)
assert admin.profile.pk and admin.check_password(os.environ["INITIAL_PASSWORD"])
print("Verified InvenTree administrator and profile")
'
  printf '%s\n%s\n' "$password" "$initial" | python3 -u .github/tests/inventree/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified InvenTree on native $arch"

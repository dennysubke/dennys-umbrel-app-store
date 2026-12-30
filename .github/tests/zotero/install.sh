#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "zotero check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-zotero
fixture="$RUNNER_TEMP/zotero"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec zotero-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec zotero-host umbreld client "$@"; }


target=11.0-patch.1
version=$target
phases=(install restart)
cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  cp -r "previous/$app" "$repo/"
  version=11.0
  phases=(install upgrade restart)
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install zotero'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' zotero-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name zotero-repo --network container:zotero-host \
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
       timeout 12 docker exec zotero-host umbreld client user.exists.query >/dev/null 2>&1; then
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
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 6833' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n zotero-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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
  return 1
}

service="${app}_web_1"
for phase in "${phases[@]}"; do
  if [[ $phase == upgrade ]]; then
    git -C "$repo" rm -qr -- "$app"
    cp -R "$app" "$repo/$app"
    git -C "$repo" add "$app"
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "Offer zotero $target"
    store_url=$(cat "$fixture/url")
    umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
    umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
    umbrel apps.updates.query | jq -e --arg id "$app" --arg v "$target" 'any(.[]; .id == $id and .version == $v)' >/dev/null
    umbrel apps.update.mutate --appId "$app" >/dev/null
    version=$target
  fi
  echo "Checking $phase on zotero $version"
  umbrel apps.list.query | jq -e --arg id "$app" --arg v "$version" \
    'any(.[]; .id == $id and .version == $v and .appProxyAuth.enabled)' >/dev/null
  wait_for_service "$service"
  for instance in $(host docker ps -q --filter "label=com.docker.compose.project=$app"); do
    image=$(host docker inspect -f '{{.Image}}' "$instance")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$instance" | jq -e '.[0] | .State.Running and (.HostConfig.Privileged | not)' >/dev/null
  done
  image=$(host docker inspect -f '{{.Image}}' "$service")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  if [[ $version == "$target" ]]; then
    host docker exec -u abc "$service" sh -ec '
      cd /exchange
      if [ "$1" = restart ]; then
        test "$(cat .exchange-test)" = retained
      else
        echo retained > .exchange-test
      fi' app "$phase"
  fi
  host docker inspect "$service" | jq -e '.[0] | .State.Running and (.HostConfig.PortBindings | length == 0)' >/dev/null
  host docker exec -u abc "$service" curl -fsS --retry 20 --retry-connrefused --retry-delay 3 http://127.0.0.1:23119/connector/ping >/dev/null
  if [[ $phase == install ]]; then
    host docker exec -u abc "$service" curl -fsS -H 'Content-Type: application/json' -H 'X-Zotero-Connector-API-Version: 3' --data '{"sessionID": "fieldstudy", "items": [{"id": 1, "itemType": "journalArticle", "title": "Alpine Pollen Atlas", "publicationTitle": "Field Studies", "date": "2020", "creators": [{"firstName": "Ivy", "lastName": "Bell", "creatorType": "author"}], "tags": ["botany", "meadows"], "attachments": [], "abstractNote": "Observations from a spring survey of flowering plants and their pollinators."}, {"id": 2, "itemType": "journalArticle", "title": "Mapping Wild Orchids", "publicationTitle": "Field Studies", "date": "2021", "creators": [{"firstName": "Ivy", "lastName": "Bell", "creatorType": "author"}], "tags": ["botany", "meadows"], "attachments": [], "abstractNote": "Observations from a spring survey of flowering plants and their pollinators."}, {"id": 3, "itemType": "journalArticle", "title": "The Meadow Calendar", "publicationTitle": "Field Studies", "date": "2022", "creators": [{"firstName": "Ivy", "lastName": "Bell", "creatorType": "author"}], "tags": ["botany", "meadows"], "attachments": [], "abstractNote": "Observations from a spring survey of flowering plants and their pollinators."}, {"id": 4, "itemType": "journalArticle", "title": "Summer Flight Patterns", "publicationTitle": "Field Studies", "date": "2023", "creators": [{"firstName": "Ivy", "lastName": "Bell", "creatorType": "author"}], "tags": ["botany", "meadows"], "attachments": [], "abstractNote": "Observations from a spring survey of flowering plants and their pollinators."}, {"id": 5, "itemType": "journalArticle", "title": "Seed Banks and Soil", "publicationTitle": "Field Studies", "date": "2024", "creators": [{"firstName": "Ivy", "lastName": "Bell", "creatorType": "author"}], "tags": ["botany", "meadows"], "attachments": [], "abstractNote": "Observations from a spring survey of flowering plants and their pollinators."}, {"id": 6, "itemType": "journalArticle", "title": "Plants of the High Pass", "publicationTitle": "Field Studies", "date": "2025", "creators": [{"firstName": "Ivy", "lastName": "Bell", "creatorType": "author"}], "tags": ["botany", "meadows"], "attachments": [], "abstractNote": "Observations from a spring survey of flowering plants and their pollinators."}]}' http://127.0.0.1:23119/connector/saveItems
    sleep 5
  fi
  host docker exec -u abc "$service" sh -ec 'grep -aql "Alpine Pollen Atlas" /config/Zotero/zotero.sqlite*'
  printf '%s\n' "$password" | python3 -u .github/tests/zotero/browser.py "$domain" "$phase" "$fixture" "$version"

  if [[ $phase != restart && $version == "$target" ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified zotero on native $arch"

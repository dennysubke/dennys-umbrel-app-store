#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "tiny-tiny-rss check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-tiny-tiny-rss
fixture="$RUNNER_TEMP/tiny-tiny-rss"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec tiny-tiny-rss-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec tiny-tiny-rss-host umbreld client "$@"; }


target=2026.12.27
version=$target
phases=(install restart)
cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  cp -r "previous/$app" "$repo/"
  version=2026.12.27
  phases=(install upgrade restart)
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install tiny-tiny-rss'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' tiny-tiny-rss-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name tiny-tiny-rss-repo --network container:tiny-tiny-rss-host \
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
       timeout 12 docker exec tiny-tiny-rss-host umbreld client user.exists.query >/dev/null 2>&1; then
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
    for unit in db reader web updater; do
      host docker logs --tail 40 "${app}_${unit}_1" 2>&1 | grep -Eio 'permission denied|not permitted|no new privileges|not found|fatal error|could not connect|no such file|role .* does not exist|database .* does not exist|unhealthy|invalid argument|syntax error|read-only file system|could not translate host name|ready to handle connections|sudo:|rsync error|SQLSTATE\[[A-Z0-9]+\]' | sort -u || true
    done
    grep -Eio 'unhealthy|invalid config|dependency failed|port is already allocated|permission denied|manifest unknown|timed out|toomanyrequests|context deadline exceeded|not found|connection refused' "$fixture/install.log" | sort -u || true
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 6756' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n tiny-tiny-rss-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "Offer tiny-tiny-rss $target"
    store_url=$(cat "$fixture/url")
    umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
    umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
    umbrel apps.updates.query | jq -e --arg id "$app" --arg v "$target" 'any(.[]; .id == $id and .version == $v)' >/dev/null
    umbrel apps.update.mutate --appId "$app" >/dev/null
    version=$target
  fi
  echo "Checking $phase on tiny-tiny-rss $version"
  umbrel apps.list.query | jq -e --arg id "$app" --arg v "$version" \
    'any(.[]; .id == $id and .version == $v and .appProxyAuth.enabled)' >/dev/null
  wait_for_service "${app}_db_1"
  wait_for_service "${app}_reader_1"
  wait_for_service "${app}_updater_1"
  wait_for_service "$service"
  if [[ $phase == install ]]; then
    host docker exec "${app}_db_1" psql -U reader -d reader -v ON_ERROR_STOP=1 -c "INSERT INTO ttrss_feed_categories(owner_uid,title) SELECT id,'Weekend reading' FROM ttrss_users WHERE login='admin'"
    host docker exec "${app}_db_1" psql -U reader -d reader -v ON_ERROR_STOP=1 -c "INSERT INTO ttrss_feeds(owner_uid,title,feed_url,cat_id,last_updated,update_interval) SELECT owner_uid,'Field notes','https://example.invalid/feed',id,NOW(),-1 FROM ttrss_feed_categories WHERE title='Weekend reading'"
    host docker exec "${app}_db_1" psql -U reader -d reader -v ON_ERROR_STOP=1 -c "
WITH articles AS (
INSERT INTO ttrss_entries(title,guid,link,updated,content,content_hash,date_entered,date_updated,author)
SELECT title,'field-'||n,'https://example.invalid/'||n,now()-n*interval '1 hour',(ARRAY['<p>Leave the main path just before the old wooden bridge. A narrow trail follows the river upstream through a stand of silver birches.</p><h3>At the water’s edge</h3><p>Look for the pale line of stones on the far bank. It marks the height of the last winter flood. In summer, the same stones make a sunny perch for grey wagtails.</p>', '<p>The first sign was a flash of rust against the grey sky. Then the bird turned, showing its unmistakable forked tail.</p><p>We counted four kites above the valley that afternoon, riding the warm air rising from the fields.</p>', '<p>Start with a warm layer, a sleeping mat and a red torch. Pack your star chart near the top so you can find it without turning on a bright light.</p>', '<p>Listen for the sharp call of a woodpecker in the canopy. Look for treecreepers climbing in spirals up the trunk.</p>', '<p>Closely spaced isobars indicate stronger winds. Check the time of the forecast before planning a route.</p>', '<p>Take a break on the sheltered side of the hill before crossing the exposed saddle.</p>', '<p>At dawn, ice crystals trace the veins of fallen leaves.</p>', '<p>Begin with a pale wash and leave the white of the paper for the breaking waves.</p>', '<p>The old tracks are gone, but the platform still marks the start of the walk.</p>', '<p>Keep a record of the first blossoms and the last swallows.</p>', '<p>Start with petal shape and the arrangement of the leaves.</p>', '<p>Find the two stars at the edge of the Big Dipper to locate Polaris.</p>'])[n],md5(title),now(),now(),'Field notes'
FROM unnest(ARRAY['Walking the river trail before breakfast','The quiet return of the red kite','What to pack for a night under the stars','A pocket guide to woodland birds','Five ways to read a weather map','Finding shelter on a windy ridge','The first frost of the season','Sketching the coast in watercolour','Following an old railway through the hills','A field journal for every season','Learning the names of wildflowers','How to navigate by the stars']) WITH ORDINALITY AS t(title,n) RETURNING id,guid)
INSERT INTO ttrss_user_entries(ref_id,uuid,feed_id,owner_uid,marked,tag_cache,label_cache)
SELECT a.id,md5(a.guid),f.id,f.owner_uid,a.id%3=0,'','' FROM articles a CROSS JOIN ttrss_feeds f WHERE f.title='Field notes';"
  fi
  for instance in $(host docker ps -q --filter "label=com.docker.compose.project=$app"); do
    image=$(host docker inspect -f '{{.Image}}' "$instance")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$instance" | jq -e '.[0] | .State.Running and (.HostConfig.Privileged | not)' >/dev/null
  done
  image=$(host docker inspect -f '{{.Image}}' "$service")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$service" | jq -e '.[0] | .State.Running and (.HostConfig.PortBindings | length == 0)' >/dev/null
  printf '%s\n' "$password" | READER_PASS="$(host docker exec "${app}_reader_1" printenv ADMIN_USER_PASS)" python3 -u .github/tests/tiny-tiny-rss/browser.py "$domain" "$phase" "$fixture" "$version"
  if [[ $phase != restart && $version == "$target" ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified tiny-tiny-rss on native $arch"

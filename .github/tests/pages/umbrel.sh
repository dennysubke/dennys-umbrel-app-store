#!/usr/bin/env bash
# All operations run against the disposable umbrelOS host in this workflow.
set -euo pipefail
umask 077
scenario=$1
app=denny-pages
fixture=$(mktemp -d)
repository="$fixture/repositories/umbrel-apps.git"
origin=http://127.0.0.1:8377
version=$(sed -n 's/^version: "\(.*\)"/\1/p' "$app/umbrel-app.yml")
baseline=b85d4b9922b799dc0745622f40ecce54fefd1d3d
host() { timeout --kill-after=5s 300 docker exec pages-host "$@"; }
umbrel() { host umbreld client "$@"; }
request() { curl --noproxy '*' -fsS --max-time 10 -H "Origin: $origin" "$@"; }
commit_package() {
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}
ready() {
  for i in {1..80}; do
    if request "$origin/api/health" 2>/dev/null | jq -e --arg v "$1" '.ok and .version == $v and .managed_tor_available' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for Pages $1"
  return 1
}
login() {
  request "$origin/admin" | grep -iq 'Pages'
  request "$origin/api/auth/status" | jq -e '.configured and (.authenticated | not) and (.auth_disabled | not)' >/dev/null
  umbrel apps.details.query --appId "$app" |
    jq -ce '.credentials | select(.password | length > 10) | {password}' |
    request --json @- -c "$fixture/cookies" "$origin/api/auth/login" | jq -e '.ok' >/dev/null
}
verify_sites() {
  request -b "$fixture/cookies" "$origin/api/dashboard" |
    jq -e '.totals.published==1 and .totals.drafts==1' >/dev/null
  request "$origin/p/test-site/" | grep -q 'Sample Website'
  [[ $(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' "$origin/p/test-draft/") == 404 ]]
  request -b "$fixture/cookies" "$origin/p/test-draft/?preview=1" | grep -q 'Sample Draft'
}

mkdir -p "$repository"
if [[ $scenario == upgrade ]]; then
  git fetch --quiet --depth=1 origin "$baseline"
  git archive "$baseline" "$app" umbrel-app-store.yml | tar -xf - -C "$repository"
  initial=0.1.2
else
  cp -R "$app" umbrel-app-store.yml "$repository/"
  initial=$version
fi
git -C "$repository" init -q --initial-branch=main
commit_package "Install Pages $initial"
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 >/dev/null
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
trap 'echo "Pages check failed on line $LINENO" >&2' ERR
for i in {1..90}; do
  if [[ -s "$fixture/url" ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password "$(openssl rand -hex 24)" >/dev/null
store_url=$(cat "$fixture/url")
umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
echo "Installing Pages $initial through Umbrel"
if ! umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
  if grep -Fq 'legacy-compat/docker-compose.yml up' "$fixture/install.log"; then
    host docker compose --project-name umbrel --file /opt/umbreld/source/modules/apps/legacy-compat/docker-compose.yml pull
    umbrel apps.install.mutate --appId "$app" >/dev/null
  else
    grep -m1 'TRPCClientError: ' "$fixture/install.log" | cut -c 1-160 || true
    exit 1
  fi
fi
ready "$initial"
login
request -b "$fixture/cookies" --json '{"name":"Sample Website","slug":"test-site","template":"portfolio"}' "$origin/api/sites" >/dev/null
request -b "$fixture/cookies" --json '{"name":"Sample Draft","slug":"test-draft","template":"docs","published":false}' "$origin/api/sites" >/dev/null
verify_sites

if [[ $scenario == upgrade ]]; then
  cp -R "$app/." "$repository/$app/"
  commit_package "Offer Pages $version"
  umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
  umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
  umbrel apps.updates.query | jq -e --arg id "$app" --arg v "$version" 'any(.[]; .id == $id and .version == $v)' >/dev/null
  echo "Updating Pages to $version with the native Umbrel updater"
  umbrel apps.update.mutate --appId "$app" >/dev/null
  ready "$version"
  login
  verify_sites
fi

echo 'Restarting and checking the same sites and credentials'
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready "$version"
login
verify_sites
host docker exec denny-pages_web_1 sh -ec 'test ! -e /site-socket/pages.sock && test -z "${TOR_ONION_TARGET:-}"'
host docker inspect denny-pages_web_1 | jq -e '.[0] | (.HostConfig.Privileged | not) and any(.Mounts[]; .Destination=="/site-socket" and .RW)' >/dev/null
host docker inspect denny-pages_tor_1 | jq -e '.[0] | any(.Mounts[]; .Destination=="/site-socket" and (.RW | not))' >/dev/null
echo "Verified Pages $version after $scenario and restart on $(uname -m)"

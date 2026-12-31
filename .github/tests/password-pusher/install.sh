set -euo pipefail
sudo install -d -o 1000 -g 1000 -m 755 tmpstore
fixture="$PWD"
trap 'docker rm -fv lab >/dev/null 2>&1 || true; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked pglombardo/pwpush:2.21.0@sha256:e20b99e5682bb9937fb1a3211942c7ad73f467ae0ac16ac3e44f18e654ab3e62
docker network create --internal studio
export PWPUSH_MASTER_KEY=$(openssl rand -hex 32) SECRET_KEY_BASE=$(openssl rand -hex 64)
docker image inspect -f '{{.Config.WorkingDir}} {{.Config.User}}' pglombardo/pwpush:2.21.0@sha256:e20b99e5682bb9937fb1a3211942c7ad73f467ae0ac16ac3e44f18e654ab3e62
docker run --rm --network none --user 1000:1000 --cap-drop ALL --entrypoint /bin/sh pglombardo/pwpush:2.21.0@sha256:e20b99e5682bb9937fb1a3211942c7ad73f467ae0ac16ac3e44f18e654ab3e62 -ec 'pwd;ls -la storage; command -v sha256sum'
set +e
timeout 42 docker run --rm -v "$PWD/tmpstore:/opt/PasswordPusher/storage" -v "$PWD/.github/tests/password-pusher/probe.sh:/probe.sh:ro" --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges --log-driver none -e PWPUSH_MASTER_KEY -e SECRET_KEY_BASE -e PWP__ALLOW_ANONYMOUS=false -e PWP__DISABLE_SIGNUPS=true -e PWP__CHECK_FOR_UPDATES=false -e PWP__SECURE_COOKIES=true -e PWP__ENABLE_USER_ACCOUNT_EMAILS=false -e RAILS_LOG_TO_STDOUT=true -e PORT=5100 --entrypoint /bin/sh pglombardo/pwpush:2.21.0@sha256:e20b99e5682bb9937fb1a3211942c7ad73f467ae0ac16ac3e44f18e654ab3e62 /probe.sh 2>&1 | grep --line-buffered -Eio 'permission denied|read-only file system|[a-zA-Z:]+Error|no such file|[A-Za-z]+Exception|not found|cannot open|failed to open|migrating database|starting foreman|listening on|missing or empty|invalid key|database is locked|unable to open database file|key length|too short|exists already|cannot load|no such table|not writable|not a directory|unable to load|key must be [0-9]+|not set|exited with code [0-9]+|operation not permitted|not enough|must be at least [0-9]+' | sort | uniq -c
printf 'Exit: %s\n' "${PIPESTATUS[0]}"
sudo stat -c '%u:%g %a %s' tmpstore/db/production.sqlite3

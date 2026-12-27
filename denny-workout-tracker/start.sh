#!/bin/sh
# Provision only an empty installation. Never reset a user-managed password.
set -eu
umask 077
cd /data
if [ ! -f .provisioned ]; then
  if [ ! -f .installing ]; then
    [ ! -e database.db ] || { echo 'Unrecognized database; restore the full workouts directory.' >&2; exit 1; }
    touch .installing
  fi
  echo 'Preparing local administrator'
  WT_BIND=127.0.0.1:18080 /app/workout-tracker >/dev/null 2>&1 &
  pid=$!
  trap 'kill "$pid" 2>/dev/null || true' EXIT
  base=http://127.0.0.1:18080
  request() { curl --noproxy '*' -fsS --max-time 10 -o /dev/null "$@"; }
  request --retry 30 --retry-connrefused --retry-delay 1 "$base/health" 2>/dev/null
  # The upstream bootstrap account uses its username as its initial password.
  # Keep the session in memory and send the new password on stdin only.
  account=admin
  login() {
    request -c - --data-urlencode password@- -d "username=$account" "$base/user/signin" | awk '$6=="token" {print $7}'
  }
  case "$INITIAL_ADMIN_PASSWORD" in ''|*[!0-9a-f]*) exit 1 ;; esac
  [ "${#INITIAL_ADMIN_PASSWORD}" = 64 ] || exit 1
  session=$(printf %s "$account" | login)
  if [ -n "$session" ]; then
    printf 'cookie = "token=%s"\ndata = "username=admin&name=Administrator&auth_source=local&active=on&admin=on&password=%s"\n' "$session" "$INITIAL_ADMIN_PASSWORD" | request -K - "$base/admin/users/1"
  fi
  # Also resumes an interrupted setup after the credential was changed.
  session=$(printf %s "$INITIAL_ADMIN_PASSWORD" | login)
  [ -n "$session" ] || { echo 'Admin initialization failed' >&2; exit 1; }
  status=$(printf 'cookie = "token=%s"\n' "$session" | request -K - -w '%{http_code}' "$base/admin")
  [ "$status" = 200 ] || exit 1
  kill "$pid"
  wait "$pid" || true
  trap - EXIT
  mv .installing .provisioned
fi
[ -s database.db ] || exit 1
unset INITIAL_ADMIN_PASSWORD session
exec /app/workout-tracker

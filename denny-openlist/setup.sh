#!/bin/sh
# Runs on loopback in a one-shot container with no external network.
set -eu
umask 077
if [ -f data/.umbrel-ready ]; then
  [ -s data/data.db ] || { echo "Restore the missing OpenList database before starting." >&2; exit 1; }
  exit 0
fi

# Use the install API. OPENLIST_ADMIN_PASSWORD would print the secret to stdout.
: "${INITIAL_PASSWORD:?Missing initial password}"
credentials=$(mktemp)
printf '{"username":"admin","password":"%s"}' "$INITIAL_PASSWORD" > "$credentials"
unset INITIAL_PASSWORD
ADDR=127.0.0.1 ./openlist server --no-prefix &
pid=$!
cleanup() {
  rm -f "$credentials"
  kill "$pid" 2>/dev/null || true
  wait "$pid" || true
}
trap cleanup EXIT
trap 'exit 1' INT TERM

api=http://127.0.0.1:5244/api
fetch() { wget -q -Y off -T 10 -O - --header 'Content-Type: application/json' "$@"; }
attempt=0
until status=$(fetch "$api/public/init_status"); do
  kill -0 "$pid"
  attempt=$((attempt + 1))
  [ "$attempt" -lt 60 ] || { echo "OpenList startup timed out." >&2; exit 1; }
  sleep 1
done

# An interrupted initial install may already have created the account or mount.
case "$status" in
  *'"initialized":false'*) fetch --post-file "$credentials" "$api/public/init/setup" | grep -q '"code":200' ;;
  *'"initialized":true'*) ;;
  *) echo "Could not read the OpenList installation status." >&2; exit 1 ;;
esac
token=$(fetch --post-file "$credentials" "$api/auth/login" | sed -n 's/.*"token":"\([^"]*\)".*/\1/p')
[ -n "$token" ] || { echo "OpenList setup login failed." >&2; exit 1; }
authorized() { fetch --header "Authorization: $token" "$@"; }
if ! authorized "$api/admin/storage/list" | grep -q '"mount_path":"/Local"'; then
  storage='{"driver":"Local","mount_path":"/Local","order_by":"name","order_direction":"asc","extract_folder":"front","enable_sign":true,"web_proxy":true,"webdav_policy":"native_proxy","addition":"{\"root_folder_path\":\"/opt/openlist/files\",\"thumbnail\":true,\"show_hidden\":false}"}'
  authorized --post-data "$storage" "$api/admin/storage/create" | grep -q '"code":200'
fi
authorized --post-data '{"path":"/Local","per_page":1}' "$api/fs/list" | grep -q '"code":200'
touch data/.umbrel-ready

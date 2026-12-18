#!/usr/bin/env bash
# Run against a new disposable instance. The cookie jar starts with the Umbrel login.
set -Eeuo pipefail
trap 'printf "Household test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
fixture=$1
origin=$2
phase=$3
request() { curl --noproxy '*' --max-time 25 -sS -H "Origin: $origin" "$@"; }
app() { request -f -b "$fixture/cookies" -c "$fixture/cookies" "$@"; }
json() { app -H 'Content-Type: application/json' --data "$2" "$origin/api/$1"; }
read_api() { app "$origin/api/v1/$1"; }
test "$(request -o /dev/null -w '%{http_code}' "$origin/api/v1/items")" = 401
if [[ $phase == setup ]]; then
  read_api auth-options | jq -e '.signUp and (.passwordReset | not)' >/dev/null
  printf '{"email":"casey@example.org","password":"%s","name":"Casey"}' "$(openssl rand -hex 21)" > "$fixture/profile"
  json auth/sign-up/email "$(cat "$fixture/profile")" | jq -e '.user.emailVerified' >/dev/null
  read_api auth-options | jq -e '.signUp == false' >/dev/null
  json auth/sign-in/email "$(cat "$fixture/profile")" >/dev/null
  json auth/organization/create '{"name":"Maple House","slug":"maple-house"}' | jq -er .id >/dev/null
  property=$(json v1/properties '{"name":"Maple House"}' | jq -er .id)
  room=$(json v1/locations "{\"name\":\"Kitchen\",\"propertyId\":\"$property\"}" | jq -er .id)
  item=$(json v1/items "{\"name\":\"Espresso machine\",\"locationId\":\"$room\",\"favorite\":true,\"valueCents\":49900}" | jq -er .id)
  echo "$item" >"$fixture/item"
  json v1/maintenance "{\"title\":\"Descale espresso machine\",\"itemId\":\"$item\",\"intervalCount\":3,\"intervalUnit\":\"month\"}" > /dev/null
  printf '%s' 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aCJkAAAAASUVORK5CYII=' | base64 -d > "$fixture/photo.png"
  app -F kind=photo -F "file=@$fixture/photo.png;type=image/png" "$origin/api/v1/items/$item/attachments" | jq -er .id >"$fixture/file"
  json v1/api-keys '{"name":"Test reader","readOnly":true,"expiresInDays":1}' | jq -er .key >"$fixture/reader"
  json v1/backup '{}' | jq -e .queued >/dev/null
  for attempt in {1..30}; do
    snapshot=$(read_api backup/snapshots | jq -r '[.data[] | select(.items == 1 and .files >= 1)][0].name // empty')
    if [[ -n "$snapshot" ]]; then break; fi
    sleep 2
  done
  test -n "$snapshot"
  echo "$snapshot" >"$fixture/snapshot"
else
  read_api auth-options | jq -e '.signUp == false' >/dev/null
  read_api maintenance | jq -e 'any(.data[]; .title == "Descale espresso machine")' >/dev/null
  json "v1/backup/snapshots/$(cat "$fixture/snapshot")/check" '{}' | jq -e .ok >/dev/null
fi
read_api "attachments/$(cat "$fixture/file")/content" > "$fixture/download.png"
cmp "$fixture/photo.png" "$fixture/download.png"
request -f -H "Authorization: Bearer $(cat "$fixture/reader")" "$origin/api/v1/items/$(cat "$fixture/item")" |
  jq -e '(.item // .).name == "Espresso machine"' >/dev/null
echo "Verified inventory, attachment and token access ($phase)"
hello='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"umbrel-ci","version":"1"}}}'
mcp() {
  request -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
    --data "$hello" "$@" "$origin/mcp"
}
test "$(mcp -o /dev/null -w '%{http_code}')" = 401
mcp -f -H "Authorization: Bearer $(cat "$fixture/reader")" -o "$fixture/mcp"
grep -q '"serverInfo":{"name":"ferret"' "$fixture/mcp"

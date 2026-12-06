#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
trap 'echo "OpenTodo $mode check failed at line $LINENO" >&2' ERR
mode=$1
origin=$2
state=$3
api="$origin/api/v1"
email=owner@example.invalid
owner='{"name":"Test owner","email":"owner@example.invalid","password":"disposable-test-account"}'

request() {
  curl --noproxy '*' -fsS --max-time 15 -H "Origin: $origin" "$@"
}
session() {
  request -b "$state/cookies" "$@"
}
token_request() {
  request -H "Authorization: Bearer $(cat "$state/token")" "$@"
}

if [[ $mode == install ]]; then
  request "$origin/" -o "$state/index.html"
  grep -qi 'OpenTodo' "$state/index.html"
  request "$api/auth/status" | jq -e '.setupRequired and .setupTokenRequired' >/dev/null
  status=$(curl --noproxy '*' -sS -o "$state/denied.json" -w '%{http_code}' \
    -H "Origin: $origin" --json "$owner" "$api/auth/register")
  echo "Owner registration without a setup token returned HTTP $status"
  jq -r '.error.code // "No error code"' "$state/denied.json"
  [[ $status == 403 ]]
  jq -e '.error.code == "setup_token_invalid"' "$state/denied.json" >/dev/null

  jq --arg token "$SETUP_TOKEN" '. + {setupToken: $token}' <<<"$owner" |
    request -c "$state/cookies" --json @- "$api/auth/register" |
    jq -e '.user.role == "owner"' >/dev/null
  request "$api/auth/status" | jq -e '.setupRequired == false and .signupAllowed == false' >/dev/null
  session --json '{"name":"Sync client"}' "$api/tokens" | jq -er .secret > "$state/token"
  project=$(token_request --json '{"name":"Weekend plans"}' "$api/projects" | jq -er .id)
  jq -n --arg p "$project" '{title:"Plan the train journey",project_id:$p}' |
    token_request --json @- "$api/tasks" | jq -er .id > "$state/task"
  session -X PUT --json '{"enabled":true}' "$api/settings/caldav" | jq -e .enabled >/dev/null
  session --json '{"name":"Calendar test"}' "$api/app-passwords" | jq -er .secret > "$state/dav-password"
elif [[ $mode == restart ]]; then
  request -c "$state/cookies" --json "$owner" "$api/auth/login" | jq -e '.user.role == "owner"' >/dev/null
else
  exit 2
fi

token_request "$api/tasks/$(cat "$state/task")" | jq -e '.title == "Plan the train journey"' >/dev/null
status=$(request -u "$email:$(cat "$state/dav-password")" -X PROPFIND -H 'Depth: 0' \
  -o "$state/dav.xml" -w '%{http_code}' "$origin/dav/")
[[ $status == 207 ]]
grep -qi 'multistatus' "$state/dav.xml"

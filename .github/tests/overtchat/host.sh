#!/usr/bin/env bash
set -euo pipefail
umask 077
umbrel() { docker exec overtchat-host umbreld client "$@"; }
engine() { docker exec overtchat-host docker "$@"; }
result="$RUNNER_TEMP/overtchat-test"
mkdir -p "$result"

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name OvertChat --password disposable-overtchat-host >/dev/null
  fixture="$RUNNER_TEMP/overtchat-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r denny-overtchat umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test OvertChat package'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in $(seq 1 30); do
    [[ -s "$fixture/url" ]] && break
    sleep 1
  done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId denny-overtchat
else
  engine rm -f overtchat-ci-model >/dev/null
  umbrel apps.stop.mutate --appId denny-overtchat
  umbrel apps.start.mutate --appId denny-overtchat
fi

umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$result/ca.crt"
rm -f -- "$result/origin" "$result/ping.json"
for attempt in $(seq 1 90); do
  if effective=$(curl --silent --fail --location --max-redirs 3 --max-time 5 --noproxy '*' \
       --connect-to '::127.0.0.1:' --proto-redir '=https' --cacert "$result/ca.crt" \
       --output "$result/ping.json" --write-out '%{url_effective}' http://127.0.0.1:4718/api/ping) &&
       [[ $effective =~ ^https://[a-zA-Z0-9.-]+\.local:4718/api/ping$ ]] &&
       jq -e '.ok and .name == "overtchat"' "$result/ping.json" >/dev/null; then
    printf '%s\n' "${effective%/api/ping}" > "$result/origin"
    break
  fi
  sleep 2
done
[[ -s "$result/ping.json" ]] && jq -e '.ok' "$result/ping.json" >/dev/null
test -s "$result/origin"

if [[ $1 == install ]]; then
  engine logs denny-overtchat_web_1 2>&1 | sed -nE 's/.*setup code ([[:alnum:]]{4}-[[:alnum:]]{4}-[[:alnum:]]{4})\..*/\1/p' | tail -1 > "$result/code"
  test -s "$result/code"
  # Ensure the search sidecar accepts the JSON requests used by OvertChat.
  for attempt in $(seq 1 30); do
    if engine exec denny-overtchat_web_1 node -e "fetch('http://searxng:8080/search?q=Umbrel&format=json',{signal:AbortSignal.timeout(18000)}).then(r=>r.json()).then(b=>{if(!Array.isArray(b.results))process.exit(1)}).catch(()=>process.exit(1))"; then
      break
    fi
    [[ $attempt -lt 30 ]] || exit 1
    sleep 2
  done
  image=$(engine inspect --format '{{.Config.Image}}' denny-overtchat_web_1)
  # Exercise the same Docker hostname and OpenAI endpoint documented for the official Ollama app.
  engine run --detach --name overtchat-ci-model --network umbrel_main_network --network-alias ollama_ollama_1 --entrypoint node "$image" -e "$(cat .github/tests/overtchat/model.cjs)" >/dev/null
fi

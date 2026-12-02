#!/usr/bin/env bash
set -euo pipefail

umbrel() { docker exec postiz-test umbreld client "$@"; }

if [[ "$1" == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Postiz --password disposable-postiz-host >/dev/null
  fixture="$RUNNER_TEMP/postiz-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -a official-candidate/postiz "$repository/"
  printf '%s\n' 'id: postiz' 'name: Postiz test repository' > "$repository/umbrel-app-store.yml"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Postiz package'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in $(seq 1 30); do
    if [[ -s "$fixture/url" ]]; then break; fi
    sleep 1
  done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId postiz
  umbrel apps.list.query | jq -e 'any(.[]; .id == "postiz" and .requiresHttps == true)' >/dev/null
elif [[ "$1" == https || "$1" == http ]]; then
  canonical="$1://localhost:4007"
  umbrel apps.setSettings.mutate --appId postiz \
    --environment "$(jq -cn --arg url "$canonical" '[{name:"POSTIZ_PUBLIC_URL",value:$url}]')" >/dev/null
  for attempt in $(seq 1 90); do
    if [[ "$(docker exec postiz-test docker exec postiz_postiz_1 printenv POSTIZ_PUBLIC_URL 2>/dev/null || true)" == "$canonical" ]]; then break; fi
    sleep 2
  done
else
  umbrel apps.stop.mutate --appId postiz
  umbrel apps.start.mutate --appId postiz
fi

for attempt in $(seq 1 150); do
  if curl -fsS --max-time 4 http://127.0.0.1:4007/api/auth/can-register 2>/dev/null | jq -e '(.register | type) == "boolean"' >/dev/null; then
    docker exec postiz-test docker exec postiz_temporal_1 temporal operator namespace describe --address temporal:7233 --namespace default >/dev/null
    # Confirm that Postiz itself has a workflow worker polling the main queue.
    if docker exec postiz-test docker exec postiz_postiz_1 node -e '
      const {Connection} = require("@temporalio/client");
      (async () => {
        const c = await Connection.connect({address: process.env.TEMPORAL_ADDRESS});
        try {
          const q = await c.workflowService.describeTaskQueue({namespace:"default", taskQueue:{name:"main"}, taskQueueType:1});
          if (!q.pollers.length) process.exitCode = 1;
        } finally { await c.close(); }
      })().catch(() => { process.exitCode = 1; });
    '; then
      if [[ "$1" == install ]]; then
        # Check the package's new-install credential contract without printing any values.
        docker exec postiz-test docker exec postiz_postiz_1 node -e '
          const connection = new URL(process.env.DATABASE_URL);
          if (!connection.password || !process.env.JWT_SECRET || connection.password === process.env.JWT_SECRET) process.exit(1);'
        appdb="$(docker exec postiz-test docker exec postiz_postgres_1 printenv POSTGRES_PASSWORD)"
        workflowdb="$(docker exec postiz-test docker exec postiz_temporal-postgres_1 printenv POSTGRES_PASSWORD)"
        [[ -n "$appdb" && -n "$workflowdb" && "$appdb" != "$workflowdb" ]]
      fi
      exit 0
    fi
  fi
  sleep 3
done
echo 'Postiz did not become ready through the Umbrel gateway' >&2
exit 1

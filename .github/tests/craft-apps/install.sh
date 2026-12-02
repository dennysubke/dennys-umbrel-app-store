#!/usr/bin/env bash
set -euo pipefail

umbrel() { docker exec craft-test umbreld client "$@"; }
inside() { docker exec craft-test docker exec denny-craft-apps_web_1 "$@"; }
wait_for_desktop() {
  for attempt in $(seq 1 90); do
    if inside sh -c 'curl -fsS -o /dev/null http://127.0.0.1:3000/ && test -f /config/Desktop/ai.storyteller.photocraft.desktop' 2>/dev/null; then
      return 0
    fi
    sleep 3
  done
  return 1
}

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 3
done
umbrel user.register.mutate --name Craft --password local-craft-test-password >/dev/null

# Serve the package under test, including unmerged changes, to the native installer.
fixture="$RUNNER_TEMP/craft-store"
repository="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repository"
cp -r denny-craft-apps umbrel-app-store.yml "$repository/"
git -C "$repository" init -q --initial-branch=main
git -C "$repository" add .
git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test package'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 30); do
  if [[ -s "$fixture/url" ]]; then break; fi
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId denny-craft-apps
wait_for_desktop

inside sh -ec 'for app in photocraft vectorcraft filmcraft lightcraft pdfcraft effectcraft designcraft figcraft texturecraft materialcraft; do command -v "$app"; test -s "/config/Desktop/ai.storyteller.$app.desktop"; done'
inside s6-setuidgid abc sh -ec 'echo saved > /config/craft-restart-test'
umbrel apps.stop.mutate --appId denny-craft-apps
umbrel apps.start.mutate --appId denny-craft-apps
wait_for_desktop
inside s6-setuidgid abc sh -ec 'test "$(cat /config/craft-restart-test)" = saved'

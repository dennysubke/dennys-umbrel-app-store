#!/usr/bin/env bash
set -euo pipefail

umbrel() { docker exec craft-test umbreld client "$@"; }
inside() { docker exec craft-test docker exec artcraft_desktop_1 "$@"; }
wait_for_desktop() {
  for attempt in $(seq 1 90); do
    if inside sh -c 'curl -fsS --user "$CUSTOM_USER:$PASSWORD" -o /dev/null http://127.0.0.1:3000/ && test -f /config/Desktop/ai.storyteller.photocraft.desktop' 2>/dev/null; then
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
cp -r official-pr/artcraft "$repository/"
printf 'id: artcraft\nname: ArtCraft integration test\n' > "$repository/umbrel-app-store.yml"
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
umbrel apps.install.mutate --appId artcraft
wait_for_desktop

inside sh -ec 'test "$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:3000/)" = 401'
umbrel apps.details.query --appId artcraft | jq -e '.version=="0.23.1-ls21" and .credentials.username=="umbrel" and (.credentials.password | length > 0) and .requiresHttps' >/dev/null
inside sh -ec 'for app in photocraft vectorcraft filmcraft lightcraft pdfcraft effectcraft designcraft figcraft texturecraft materialcraft; do command -v "$app"; test -s "/config/Desktop/ai.storyteller.$app.desktop"; done'
inside s6-setuidgid abc sh -ec 'echo saved > /config/craft-restart-test'
umbrel apps.stop.mutate --appId artcraft
umbrel apps.start.mutate --appId artcraft
wait_for_desktop
inside s6-setuidgid abc sh -ec 'test "$(cat /config/craft-restart-test)" = saved'

# Start with a private desktop, then grant precisely one folder through Umbrel Files.
if inside mountpoint -q /projects; then
  echo 'A fresh install already has a projects mount' >&2
  exit 1
fi
umbrel files.createDirectory.mutate --path /Home/Craft-test >/dev/null
umbrel apps.setSettings.mutate --appId artcraft \
  --folderAccess '[{"id":"projects","sourcePath":"/Home/Craft-test"}]' >/dev/null
# Settings saves return while Umbrel is still recreating the container.
for attempt in $(seq 1 90); do
  if inside mountpoint -q /projects 2>/dev/null; then break; fi
  sleep 2
done
inside mountpoint -q /projects
wait_for_desktop
inside s6-setuidgid abc cp /usr/share/icons/hicolor/48x48/apps/ai.storyteller.photocraft.png /projects/Craft-proof.png
umbrel files.list.query --path /Home/Craft-test | jq -e 'any(.. | objects; .name? == "Craft-proof.png")' >/dev/null

# Use the same inner desktop as a launch from the app menu. Check for a rendered
# Wayland toplevel or a visible XWayland window, whichever the editor selected.
inside s6-setuidgid abc env HOME=/config XDG_RUNTIME_DIR=/config/.XDG WAYLAND_DISPLAY=wayland-0 DISPLAY=:0 sh -ec '
  WAYLAND_DEBUG=client photocraft /projects/Craft-proof.png >/tmp/craft-photocraft-test.log 2>&1 &
  editor_pid=$!
  for attempt in $(seq 1 60); do
    if { grep -Eiq "xdg_toplevel.*set_title.*(PhotoCraft|Craft-proof)" /tmp/craft-photocraft-test.log &&
         grep -Eq "wl_surface.*attach\\(wl_buffer" /tmp/craft-photocraft-test.log; } ||
       xdotool search --onlyvisible --name "(PhotoCraft|Craft-proof)" >/dev/null 2>&1; then
      echo "PhotoCraft rendered a project window on the streamed desktop."
      exit 0
    fi
    kill -0 "$editor_pid" 2>/dev/null || break
    sleep 1
  done
  tail -n 25 /tmp/craft-photocraft-test.log >&2
  exit 1
'

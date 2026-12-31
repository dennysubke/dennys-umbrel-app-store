#!/usr/bin/env bash
set -euo pipefail
app=denny-automatic-ripping-machine
image=$(awk '$1 == "image:" {print $2}' "$app/docker-compose.yml")
[[ $image =~ ^automaticrippingmachine/automatic-ripping-machine:2\.25\.0@sha256:[0-9a-f]{64}$ ]]
bash -n "$app/exports.sh"
sh -n "$app/hooks/pre-start"
test -x "$app/hooks/pre-start"
if grep -F '$' "$app/launcher.py.template"; then exit 1; fi
python3 .github/tests/automatic-ripping-machine/test_drives.py
docker buildx imagetools inspect --raw "$image" | jq -e '
  [.manifests[].platform | select(.os=="linux") | .architecture] |
  (index("amd64")!=null and index("arm64")!=null)'
# Resolve the app service alone. Umbrel supplies the app_proxy image.
export APP_DATA_DIR="$RUNNER_TEMP/arm-compose" UMBREL_ROOT="$RUNNER_TEMP" APP_PASSWORD=fixture-only
mkdir -p "$APP_DATA_DIR"
cp "$app"/{none,optical}.yml "$APP_DATA_DIR/"
export APP_DARM_GROUP=24 APP_DARM_SR=sr2 APP_DARM_INODE=321
export APP_DARM_SR2=sr5 APP_DARM_INODE2=654
envsubst < "$app/pair.yml.template" > "$APP_DATA_DIR/pair.yml"
for mode in none optical pair; do
  export APP_DARM_ACCESS=$mode
  sed '/^  app_proxy:/,/^  web:/{ /^  web:/!d; }' "$app/docker-compose.yml" |
    docker compose -p arm-fixture -f - config --format json |
    jq -e --arg mode "$mode" '.services.web |
      (.user == "1000:1000") and .read_only and (.cap_drop == ["ALL"]) and
      ((.ports | length) == 0) and
      (if $mode == "none" then
         (.devices | length == 0) and all(.volumes[]; .target != "/run/udev/data")
       else
         ((.devices | sort_by(.source)) == (
           (if $mode == "pair" then ["sr2","sr5"] else ["sr2"] end) |
           map({source: ("/dev/" + .),target: ("/dev/" + .),permissions: "r"}))) and
         (.group_add == ["24"]) and
         any(.volumes[]; .source == "/run/udev/data" and .read_only)
       end)'
done

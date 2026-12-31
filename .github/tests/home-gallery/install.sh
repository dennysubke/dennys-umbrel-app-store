set -euo pipefail
mkdir shots data pictures
python .github/tests/home-gallery/scenario.py
sudo chown 1000:1000 data
docker network create --internal isolated
trap 'docker rm -fv lab api >/dev/null || true; docker network rm isolated >/dev/null' EXIT
run=(docker run -d --network isolated --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges)
"${run[@]}" --name api -e BACKEND=wasm xemle/home-gallery-api-server:c05926f5@sha256:40150de7a85292538fd0edcf9e101d4716ea7c2dae7293caa344d124429d6f76
ready(){
  local addr
  addr=$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' "$1")
  for n in {1..100}; do
    if curl -fs "http://$addr:3000/$2" -o /dev/null;then return 0;fi
    if [[ $(docker inspect -f '{{.State.Running}}' "$1") != true ]];then break;fi
    sleep 2
  done
  docker logs "$1" 2>&1 | grep -Ei 'error|failed|permission|not found' | grep -Eiv 'key|token|password|secret|auth|cookie|https?://' | cut -c1-160 | python3 -c 'import sys;print("".join(sys.stdin.readlines()[-6:]))' || true
  return 1
}
ready api health
"${run[@]}" --name lab -v "$PWD/data:/data" -v "$PWD/pictures:/pictures:ro" -v "$PWD/.github/tests/home-gallery/config.yml:/gallery.yml:ro" -e GALLERY_CONFIG=/gallery.yml -e GALLERY_API_SERVER=http://api:3000 -e GALLERY_WATCH_POLL_INTERVAL=15 xemle/home-gallery:1.22.0@sha256:fbfd4b804ea2677cb154fb79fbfa37586cc0242e0d71661504ee423250ff756a run server
ready lab api/version
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):3000
python .github/tests/home-gallery/browser.py "$url" fresh

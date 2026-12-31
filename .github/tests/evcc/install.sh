set -eu
mkdir shots
docker network create --internal isolated
trap 'docker rm -f lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
for mode in fresh demo; do
  args=()
  if [[ $mode == demo ]]; then args=(--demo); fi
  docker run -d --name lab --network isolated --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /work:uid=1000,gid=1000,mode=0700 -e HOME=/work -e EVCC_DATABASE_DSN=/work/evcc.db evcc/evcc:0.321.1@sha256:4ab9d053d1628fa7df7f4be1b564554596482e6069b613f9b0205a07b30958f6 evcc "${args[@]}"
  url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):7070
  curl --retry 8 --retry-connrefused --retry-max-time 55 -fsS "$url/" -o /dev/null
  python .github/tests/evcc/browser.py "$url" "$mode"
  docker rm -f lab
done

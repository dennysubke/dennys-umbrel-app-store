set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab sink; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked foxxmd/multi-scrobbler:0.21.7@sha256:7c4925fd2ea9e50e2ce1926a8e91e45e87a10af5806f53c60ff90018e1d54ad6
pull_checked python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e
docker network create --internal studio
mkdir state
python3 .github/tests/multi-scrobbler/config.py state sink
sudo chown 1000:1000 state
export ADMIN_SETUP_PW=$(openssl rand -hex 21)
docker run -d --name sink --network studio --cap-drop ALL --user 1000:1000 --read-only -v "$PWD/.github/tests/multi-scrobbler/sink.py:/sink.py:ro" python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e python /sink.py
docker run -d --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges -v "$PWD/state:/config" -e ADMIN_SETUP_PW foxxmd/multi-scrobbler:0.21.7@sha256:7c4925fd2ea9e50e2ce1926a8e91e45e87a10af5806f53c60ff90018e1d54ad6
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab):9078
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' sink)
export RECEIVER=http://$ip:8444/
for n in {1..70};do curl -fs "$url/api/version" -o /dev/null && break;sleep 1;done
curl -fs "$url/api/version" -o /dev/null
python3 .github/tests/multi-scrobbler/browser.py "$url" fresh

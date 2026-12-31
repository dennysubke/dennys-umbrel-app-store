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
pull_checked athou/commafeed:8.0.0@sha256:90080b0b032ff2b7c2dc7f0008cb2eeb56ed5eb9b56a28e2704365390c830018
pull_checked python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e
docker network create --internal --subnet 192.0.2.0/24 studio
mkdir state
sudo chown 1000:1000 state
docker run -d --name sink --network studio --ip 192.0.2.9 --cap-drop ALL --user 1000:1000 --read-only -v "$PWD/.github/tests/commafeed/feed.py:/feed.py:ro" python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e python /feed.py
docker run -d --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges -v "$PWD/state:/commafeed/data" -e COMMAFEED_HTTP_CLIENT_BLOCK_LOCAL_ADDRESSES=true -e COMMAFEED_USERS_ALLOW_REGISTRATIONS=false -e COMMAFEED_USERS_CREATE_DEMO_ACCOUNT=false -e COMMAFEED_USERS_MINIMUM_PASSWORD_LENGTH=12 -e QUARKUS_HTTP_AUTH_FORM_COOKIE_NAME=denny_commafeed_session athou/commafeed:8.0.0@sha256:90080b0b032ff2b7c2dc7f0008cb2eeb56ed5eb9b56a28e2704365390c830018
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab):8082
for n in {1..70};do curl -fs "$url/" -o /dev/null && break;sleep 1;done
curl -fs "$url/" -o /dev/null
python3 .github/tests/commafeed/browser.py "$url" fresh

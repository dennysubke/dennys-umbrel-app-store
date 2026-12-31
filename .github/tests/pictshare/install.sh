set -euo pipefail
mkdir shots data logs
sudo chown 1000:1000 data logs
docker network create --internal isolated
trap 'docker rm -fv lab >/dev/null || true; docker network rm isolated >/dev/null' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/hascheksolutions/pictshare:3.10.3@sha256:c2dbd4b2086ca126b52eddda930cf15f039505a8203c174c4caa421e58d17d1e
docker run -d --network isolated --name lab --log-driver none --cap-drop ALL --cap-add CHOWN --security-opt no-new-privileges -v "$PWD/data:/app/public/data" -v "$PWD/logs:/app/public/logs" -e REDIS_CACHING=false -e MAX_UPLOAD_SIZE=32 -e CONTENTCONTROLLERS=IMAGE,TEXT,MARKDOWN,ALBUM --entrypoint /bin/sh ghcr.io/hascheksolutions/pictshare:3.10.3@sha256:c2dbd4b2086ca126b52eddda930cf15f039505a8203c174c4caa421e58d17d1e -ec 'chown 0:0 data logs; exec /etc/start.sh'
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab)
curl -fs --retry 20 --retry-connrefused --retry-delay 2 "$url/" -o /dev/null
docker exec lab printenv PICTSHARE_VERSION
python .github/tests/pictshare/browser.py "$url" fresh

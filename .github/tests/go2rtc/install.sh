set -euo pipefail
mkdir config lab shots
sudo chown 1000:1000 config
scripts=.github/tests/go2rtc
python "$scripts/draw.py" lab
cp "$scripts/feed.py" lab/
chmod -R a+rX lab
docker network create --internal isolated
trap 'docker rm -fv lab beacon >/dev/null || true; docker network rm isolated >/dev/null' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked alexxit/go2rtc:1.11.0@sha256:9d36e11da12b098efae2342c50f11e4531874762f4b275151ddb23fe8f3e2a81
pull_checked python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e
docker run -d --name beacon --network isolated --user 1000:1000 --read-only --cap-drop ALL -v "$PWD/lab:/tmp/lab:ro" python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e python /tmp/lab/feed.py
docker run -d --name lab --network isolated --user 1000:1000 --read-only --cap-drop ALL --security-opt no-new-privileges -v "$PWD/config:/config" alexxit/go2rtc:1.11.0@sha256:9d36e11da12b098efae2342c50f11e4531874762f4b275151ddb23fe8f3e2a81 go2rtc -config /config/go2rtc.yaml -config '{"app":{"modules":["api","ws","http","rtsp","mp4","hls","mjpeg"]},"rtsp":{"listen":""},"api":{"listen":":1984"}}'
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):1984
for n in {1..60};do
  curl -fs "$url/" -o /dev/null && break
  if [[ $(docker inspect -f '{{.State.Running}}' lab) != true ]];then break;fi
  sleep 1
done
diagnose(){ docker logs lab 2>&1 | grep -Ei 'error|failed|not found|denied|invalid|unavailable' | grep -Eiv 'key|pass|cookie|secret|token|auth|://|session|signature' | cut -c1-144 | sort -u | tail -10 || true; }
python "$scripts/browser.py" "$url" fresh || { diagnose;exit 1; }

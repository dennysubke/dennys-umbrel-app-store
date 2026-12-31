set -euo pipefail
mkdir config pictures lab shots
sudo chown 1000:1000 config pictures
scripts=.github/tests/motioneye
python "$scripts/draw.py" lab
cp "$scripts/feed.py" lab/
chmod -R a+rX lab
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
pull_checked ghcr.io/motioneye-project/motioneye:0.44.0@sha256:7da31d62e6c46ee8b61280f872801e429ec6f3db81bb23aca11c83863939cade
export FRAME_OWNER=$(openssl rand -hex 18)
docker run -d --name lab --network isolated --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -e FRAME_OWNER -e LANGUAGE=en -e HOME=/tmp -v "$PWD/config:/etc/motioneye" -v "$PWD/pictures:/var/lib/motioneye" -v "$PWD/lab:/tmp/lab:ro" --entrypoint python3 ghcr.io/motioneye-project/motioneye:0.44.0@sha256:7da31d62e6c46ee8b61280f872801e429ec6f3db81bb23aca11c83863939cade -c "$(<"$scripts/boot.py")"
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8765
for n in {1..60};do
  curl -fs "$url/" -o /dev/null && break
  if [[ $(docker inspect -f '{{.State.Running}}' lab) != true ]];then break;fi
  sleep 1
done
diagnose(){ docker logs lab 2>&1 | grep -Ei 'error|failed|not found|denied|invalid|unavailable' | grep -Eiv 'key|pass|cookie|secret|token|auth|://|session|signature' | cut -c1-144 | sort -u | tail -10 || true; }
docker exec -d lab python3 /tmp/lab/feed.py || { diagnose;exit 1; }
printf '%s\n' "$FRAME_OWNER" | python "$scripts/browser.py" "$url" fresh || { diagnose;exit 1; }

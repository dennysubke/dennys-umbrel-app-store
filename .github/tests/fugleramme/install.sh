set -euo pipefail
mkdir config shots
sudo chown 1000:1000 config
scripts=.github/tests/fugleramme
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
pull_checked ghcr.io/arnegiacomo/fugleramme:1.3.0@sha256:1c9d328a5e612d8c898f9772a1375ed28c192a45ebbee92080f283793d2b0499
docker run -d --name lab --network isolated --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp:rw,noexec,nosuid,size=96m -v "$PWD/config:/data" ghcr.io/arnegiacomo/fugleramme:1.3.0@sha256:1c9d328a5e612d8c898f9772a1375ed28c192a45ebbee92080f283793d2b0499
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8080
for n in {1..60};do
  curl -fs "$url/" -o /dev/null && break
  if [[ $(docker inspect -f '{{.State.Running}}' lab) != true ]];then break;fi
  sleep 1
done
diagnose(){ docker logs lab 2>&1 | grep -Ei 'error|failed|not found|denied|invalid|unavailable' | grep -Eiv 'key|pass|cookie|secret|token|auth|://|session|signature' | cut -c1-144 | sort -u | tail -10 || true; }
docker exec -d lab python -m fugleramme.fake --port 18090
docker exec lab python -c 'import socket,time
for n in range(60):
    try:
        with socket.create_connection(("127.0.0.1",18090),1):break
    except OSError:
        if n==59:raise
        time.sleep(.5)'
python "$scripts/browser.py" "$url" fresh || { diagnose;exit 1; }

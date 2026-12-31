set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked farmos/farmos:4.1.1@sha256:98b50b7194f21262442e7ac39a945e93361cb3853168ee405a999e4c3698b1fc
docker network create --internal studio
export FARM_PASSWORD=$(openssl rand -hex 12)
docker run -d --name lab --network studio --cap-drop ALL --security-opt no-new-privileges -e FARM_PASSWORD --tmpfs /var/lib/farm:uid=33,gid=33,mode=0700 -v "$PWD/.github/tests/farmos/start.sh:/run/start.sh:ro" farmos/farmos:4.1.1@sha256:98b50b7194f21262442e7ac39a945e93361cb3853168ee405a999e4c3698b1fc bash /run/start.sh
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for i in {1..150};do curl -fs "http://$ip/user/login" -o /dev/null && break; [[ $(docker inspect -f '{{.State.Running}}' lab) == true ]] || break;sleep 2;done
if ! curl -fs "http://$ip/user/login" -o /dev/null;then
  docker logs lab 2>&1 | grep -oE 'farmOS stopped at [a-z]+|Incomplete state|Permission denied|AH[0-9]+|permission denied|not found|unable to open database file|SQLSTATE\[[0-9A-Z]+\]|already exists|could not find driver|not installed|missing dependency|cannot be installed|not writable|unknown database|not supported|could not be found|requires PHP|syntax error|could not resolve|does not exist' | sort -u || true
  exit 1
fi
docker exec -w /opt/drupal/web lab /opt/drupal/vendor/bin/drush php:eval '$s=\Drupal::entityTypeManager()->getStorage("asset");foreach (["Orchard tractor","Pear sorting table","Apple press","Drip irrigation pump","Meadow mower","Harvest trailer"] as $name){$s->create(["type"=>"equipment","name"=>$name])->save();}' >/dev/null
python3 .github/tests/farmos/browser.py http://127.0.0.1:8080 fresh "$ip"

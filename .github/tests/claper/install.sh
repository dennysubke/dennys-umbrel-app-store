set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab db; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/claperco/claper:3.3.0@sha256:cbf4cecc407754a43c6473eeabd9042a0115f9fc5f2acf3b1b0a873040ec2421
pull_checked postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
docker network create --internal studio
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
docker run -d --name db --network studio --cap-drop NET_RAW --security-opt no-new-privileges -e POSTGRES_PASSWORD -e POSTGRES_DB=claper -e CLAPER_PASSWORD="$POSTGRES_PASSWORD" -v "$PWD/.github/tests/claper/init.sql:/docker-entrypoint-initdb.d/init.sql:ro" postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
for i in {1..60};do docker exec db pg_isready -q -h 127.0.0.1 -U claper -d claper && break;sleep 1;done
export INITIAL_PASSWORD=$(openssl rand -hex 18)
export SECRET_KEY_BASE=$(openssl rand -hex 48)
export CLAPER_PASSWORD="$POSTGRES_PASSWORD"
docker run -d --hostname lab --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges -e PORT=4000 -e HOME=/tmp -e ENABLE_ACCOUNT_CREATION=false -e INITIAL_PASSWORD -e CLAPER_PASSWORD -e SECRET_KEY_BASE -e BASE_URL=http://lab:4000 -v "$PWD/.github/tests/claper/start.sh:/start.sh:ro" ghcr.io/claperco/claper:3.3.0@sha256:cbf4cecc407754a43c6473eeabd9042a0115f9fc5f2acf3b1b0a873040ec2421 sh /start.sh
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
stable=0
for i in {1..70}; do
  if curl --noproxy '*' --max-time 4 -H 'Host: lab:4000' -fs "http://$ip:4000/users/log_in" | grep 'user\[password\]' >/dev/null; then
    stable=$((stable+1))
    if ((stable >= 3));then break;fi
  else
    stable=0
  fi
  sleep 1
done
if ((stable < 3));then
 docker exec lab curl -sS -m 3 -o /dev/null -w "%{http_code}" http://127.0.0.1:4000/users/log_in || true
 docker inspect -f '{{.State.Status}} {{.State.ExitCode}} oom={{.State.OOMKilled}}' lab
 curl -s -w '%{http_code}\n' -o /dev/null "http://$ip:4000/" || true
 docker exec db psql -U postgres -d claper -Atc 'SELECT count(*) FROM users' || true
 docker logs lab 2>&1 | grep -oiE 'Claper database setup failed|permission denied|ERROR|not found|eacces|failed to start|[A-Za-z.]+(Exception|Error)|[a-z_]+\.exs?:[0-9]+|:e[a-z]{3,15}|stage-[a-z]+|running ClaperWeb.Endpoint|terminated|shutdown|killed|closed|exited|exception|Oban.[A-Za-z]+|inet_tcp|nodedown|cannot|epmd|invalid|crash|timeout|fatal|denied|distribution|failed|not writable|killed|refused|missing|errno [0-9]+' | sort -u || true
 exit 1
fi
python3 .github/tests/claper/browser.py http://lab:4000 "$ip"

set -euo pipefail
mkdir shots data
sudo chown 1000:1000 data
docker network create --internal isolated
trap 'docker rm -fv lab immich pg cache >/dev/null || true; docker network rm isolated >/dev/null' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked ghcr.io/immich-app/immich-server:v4.0.1@sha256:f77527b0defb6cb2a031913d654664096258383d80888cae77c15661b9593907
pull_checked valkey/valkey:8-bookworm@sha256:fea8b3e67b15729d4bb70589eb03367bab9ad1ee89c876f54327fc7c6e618571
pull_checked ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0@sha256:bcf63357191b76a916ae5eb93464d65c07511da41e3bf7a8416db519b40b1c23
pull_checked ghcr.io/immichframe/immichframe:v1.0.41.0@sha256:207b342bdc762358308fa73d0491e9b1c3fcf256d70701c01525f1db04975848
export POSTGRES_PASSWORD=$(openssl rand -hex 24)
export DB_PASSWORD=$POSTGRES_PASSWORD
lab=(run -d --network isolated --log-driver none)
docker "${lab[@]}" --name cache valkey/valkey:8-bookworm@sha256:fea8b3e67b15729d4bb70589eb03367bab9ad1ee89c876f54327fc7c6e618571
docker "${lab[@]}" --name pg -e POSTGRES_PASSWORD -e POSTGRES_DB=immich --shm-size=256m ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0@sha256:bcf63357191b76a916ae5eb93464d65c07511da41e3bf7a8416db519b40b1c23
for n in {1..90};do docker exec pg pg_isready -h 127.0.0.1 -U postgres -d immich >/dev/null && break;sleep 1;done
docker "${lab[@]}" --name immich -e DB_PASSWORD -e DB_HOSTNAME=pg -e DB_USERNAME=postgres -e DB_DATABASE_NAME=immich -e REDIS_HOSTNAME=cache -e DISABLE_REVERSE_GEOCODING=true -e IMMICH_MACHINE_LEARNING_ENABLED=false ghcr.io/immich-app/immich-server:v4.0.1@sha256:f77527b0defb6cb2a031913d654664096258383d80888cae77c15661b9593907
unset POSTGRES_PASSWORD DB_PASSWORD
for n in {1..120};do
  if docker exec immich node -e 'fetch("http://127.0.0.1:2283/api/server/ping").then(r=>process.exit(r.ok?0:1))' 2>/dev/null;then break;fi
  sleep 2
done
export IMMICHFRAME_ADMIN_PASSWORD=$(openssl rand -hex 20)
docker run -d --name lab --network isolated --log-driver none --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -e IMMICHFRAME_ADMIN_PASSWORD -v "$PWD/data:/app/Config" ghcr.io/immichframe/immichframe:v1.0.41.0@sha256:207b342bdc762358308fa73d0491e9b1c3fcf256d70701c01525f1db04975848
url=http://$(docker inspect -f '{{.NetworkSettings.Networks.isolated.IPAddress}}' lab):8080
curl -fs --retry 30 --retry-connrefused --retry-delay 2 "$url/api/Config/Version"
cd .github/tests/immichframe
{ printf '%s\n' "$IMMICHFRAME_ADMIN_PASSWORD"; python photo.py | docker exec -i immich node -e "$(<seed.js)"; } | (cd ../../..; python .github/tests/immichframe/browser.py "$url" fresh)

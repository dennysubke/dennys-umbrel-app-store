#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal library
export FIRST_ADMIN="$(openssl rand -hex 18)" APP_SECRET="$(openssl rand -hex 32)"
docker run -d --name parts --network library --security-opt no-new-privileges -e FIRST_ADMIN -e APP_SECRET -e DATABASE_URL=sqlite:///%kernel.project_dir%/var/db/app.db -e DATABASE_SQLITE_ENFORCE_FOREIGN_KEYS=1 -e DEFAULT_LANG=en -e ALLOW_ATTACHMENT_DOWNLOADS=0 -e USE_GRAVATAR=0 -e TRUSTED_PROXIES=127.0.0.1,REMOTE_ADDR -v "$PWD/bootstrap.sh:/bootstrap:ro" -v parts-db:/var/www/html/var/db jbtronics/part-db1:2.22.5@sha256:9dcdf6da71e5c16767ad19f8687acef9365eb1624408034b1cffd2836368e8db sh /bootstrap
url="http://$(docker inspect -f '{{.NetworkSettings.Networks.library.IPAddress}}' parts)"
for n in {1..100}; do
  if ! docker inspect -f '{{.State.Running}}' parts | grep -q true; then
    docker logs parts 2>&1 | grep -Ex 'Admin initialization failed|Database migration failed' || true
    exit 1
  fi
  if curl -fsS -o /dev/null "$url/en/login" 2>/dev/null; then break; fi
  sleep 2
done
python scenario.py "$url"
docker exec -u www-data parts php -r '
$db=new PDO("sqlite:var/db/app.db");
$q=$db->prepare("SELECT COUNT(*) FROM categories WHERE name=?");
$q->execute(["Film capacitors"]);
echo "saved categories ",$q->fetchColumn(),PHP_EOL;
$anon=$db->query("SELECT group_id,permissions_data FROM users WHERE id=1")->fetch(PDO::FETCH_ASSOC);
echo "ungrouped ",(int)($anon["group_id"]===null)," empty ",(int)(json_decode($anon["permissions_data"],true)===[]),PHP_EOL;'

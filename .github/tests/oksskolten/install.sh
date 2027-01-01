#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:3000
export MEILI_MASTER_KEY=$(openssl rand -hex 32)
docker run -d --name search --network library --security-opt no-new-privileges -e MEILI_MASTER_KEY -e MEILI_ENV=production -e MEILI_NO_ANALYTICS=true getmeili/meilisearch:v1.13.3@sha256:bed3fb650e62da53145777204891159242f6ea4ce69e215b36223af4aa64a0ae
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e MEILI_MASTER_KEY -e MEILI_URL=http://search:7700 -e NODE_ENV=production -e DATABASE_URL=file:/app/data/rss.db ghcr.io/babarot/oksskolten:0.7.2@sha256:780416e0ac781b1174d883f7bec94c229fc0026526e99e7be7bba5f032581e2f
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 "$origin/api/health" -o /dev/null
docker exec -i web node <<'JS'
const db=new (require('node:sqlite').DatabaseSync)('/app/data/rss.db');
db.exec(`INSERT INTO feeds(name,url,rss_url,next_check_at) VALUES ('Field Notes','https://field.example.org','https://field.example.org/rss',datetime('now','+1 day')),('The Observatory','https://sky.example.org','https://sky.example.org/rss',datetime('now','+1 day'))`);
const rows=[['Where the glacier meets the lake','A clear morning on the northern shore','Just before sunrise, the wind dropped and the water turned to glass. For a few minutes the whole glacier appeared twice, once on the ridge and once below our feet.','We followed the shoreline east to a belt of smooth grey rocks. Here the shallow water was full of tiny bubbles, each one caught under a thin sheet of ice.'],['A closer look at the winter sky','How to find the brightest stars on a moonless night'],['Mapping the old forest trails','Following a line of mossy stones back to the river'],['Listening to the northern lights','A night in the company of a radio telescope'],['The secret life of alpine flowers','What happens in the first week after the snow melts'],['A small guide to lunar eclipses','Why the moon turns copper in the shadow of Earth'],['A notebook for the high passes','Packing light for a week above the tree line']];
rows.forEach(([title,excerpt,a,b],i)=>db.prepare(`INSERT INTO articles(feed_id,title,url,lang,excerpt,full_text,published_at,bookmarked_at) VALUES(?,?,?,'en',?,?,datetime('now',?),CASE WHEN ? THEN datetime('now') END)`).run(1+i%2,title,'https://journal.example.org/'+i,excerpt,[excerpt,a,b].filter(Boolean).join('\n\n'),`-${i+1} hours`,i%2));
JS
python scenario.py "$origin"

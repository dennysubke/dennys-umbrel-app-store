#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:8080
export pass=$(openssl rand -hex 18) POSTGRES_PASSWORD=$(openssl rand -hex 24) APP_KEY="base64:$(openssl rand -base64 32)"
export DB_PASSWORD="$POSTGRES_PASSWORD"
run=(docker run -d --network library --security-opt no-new-privileges)
"${run[@]}" --name postgres -e POSTGRES_USER=relaticle -e POSTGRES_PASSWORD postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325
"${run[@]}" --name redis redis:7-alpine@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe
for i in {1..30}; do docker exec postgres pg_isready -U relaticle && break; sleep 1; done
common=(-e APP_KEY -e APP_ENV=production -e APP_URL="$origin" -e TRUSTED_HOSTS=172.26.31.10,localhost -e DB_CONNECTION=pgsql -e DB_HOST=postgres -e DB_DATABASE=relaticle -e DB_USERNAME=relaticle -e DB_PASSWORD -e REDIS_HOST=redis -e CACHE_STORE=redis -e QUEUE_CONNECTION=redis -e BROADCAST_CONNECTION=reverb -e BROADCAST_REVERB_HOST=reverb -e BROADCAST_REVERB_PORT=8080 -e BROADCAST_REVERB_SCHEME=http -e SESSION_SECURE_COOKIE=false -e MAIL_MAILER=array -e LOG_LEVEL=error)
image=ghcr.io/relaticle/relaticle:3.25.4@sha256:7373d2712a58d5b481299c685d07b70c808cf31316472ef662eb0467c45eca88
"${run[@]}" --ip 172.26.31.10 --name web "${common[@]}" -e AUTORUN_ENABLED=true -e AUTORUN_LARAVEL_MIGRATION=true "$image"
for i in {1..120}; do curl -fs "$origin/up" -o /dev/null && break; sleep 1; done
curl -fsS "$origin/up" -o /dev/null
for service in horizon schedule:work reverb:start; do
  extra=(); if [[ $service == reverb:start ]]; then extra=(--host=0.0.0.0 --port=8080); fi
  "${run[@]}" --name "${service%:*}" "${common[@]}" "$image" php artisan "$service" "${extra[@]}"
done
docker exec -e pass web php -r 'require "vendor/autoload.php"; $app=require "bootstrap/app.php"; $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap(); exit(Illuminate\Support\Facades\Artisan::call("make:filament-user",["--panel"=>"app","--name"=>"Robin Reed","--email"=>"editor@example.org","--password"=>getenv("pass")]));' >/dev/null
python scenario.py "$origin"

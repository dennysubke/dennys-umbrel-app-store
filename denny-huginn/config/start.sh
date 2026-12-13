#!/bin/sh
set -eu
cd /app
mkdir -p tmp/pids tmp/sockets tmp/cache log
# Keep Huginn's remaining defaults. Dotenv gives real environment variables
# precedence, so passwords never need to be written into a shell script.
ln -sf .env.example .env

case "$1" in
  setup)
    bundle exec rake db:migrate
    exec bundle exec rails runner /opt/umbrel/seed.rb
    ;;
  web|worker)
    if [ "$ENABLE_SMOKESCREEN" = true ]; then
      smokescreen --listen-ip 127.0.0.1 --listen-port 4750 &
      export OUTBOUND_PROXY=http://127.0.0.1:4750
    fi
    if [ "$1" = web ]; then
      rm -f tmp/pids/puma.pid
      exec bundle exec puma -C config/puma.rb
    fi
    rm -f tmp/pids/delayed_job.pid
    exec bundle exec rails runner bin/threaded.rb
    ;;
  *) exit 64 ;;
esac

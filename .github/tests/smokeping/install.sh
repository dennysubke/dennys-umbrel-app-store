set -euo pipefail
service=smokeping-local
phase=install
version=2.9.0
host() { "$@"; }
wait_for_service() {
  local name=$1
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

docker run -d --hostname relay --health-cmd="curl -fsS http://127.0.0.1/smokeping/smokeping.cgi >/dev/null" --health-interval=10s --health-start-period=60s --name "$service" --security-opt no-new-privileges:true -p 127.0.0.1:39101:80 -e PUID=1000 -e PGID=1000 -e TZ=Etc/UTC --entrypoint /bin/sh ghcr.io/linuxserver/smokeping:2.9.0-r0-ls197@sha256:c5f23a8d4ae609b02180a25d6b76f5667064f084ffdabb6aa98c06fd66d811a0 -ec '# Replace upstream public examples before init copies missing files.
cd /defaults/smoke-conf
cat > Targets <<'"'"'EOF'"'"'
*** Targets ***
probe = Curl
menu = Top
title = HTTP latency monitor
remark = Select Local services to explore response times from this container.

+ Local
menu = Local services
title = Local services

++ Gateway
menu = Web gateway
title = Web gateway
host = 127.0.0.1
urlformat = http://%host%/

++ Graphs
menu = Graph controls
title = Graph controls
host = 127.0.0.1
urlformat = http://%host%/smokeping/js/smokeping.js

++ Charts
menu = Chart library
title = Chart library
host = 127.0.0.1
urlformat = http://%host%/smokeping/js/prototype.js
EOF
cat > Probes <<'"'"'EOF'"'"'
*** Probes ***
+ Curl
binary = /usr/bin/curl
forks = 3
pings = 5
step = 15
urlformat = http://%host%/
EOF
sed -i '"'"'s/^step .*/step = 15/;s/^pings .*/pings = 5/'"'"' Database
sed -i '"'"'s/^width = 600/width = 840/g;s/^range = 10h/range = 4m/; s/"Last 3 Hours"    3h/"Last 5 Minutes" 5m/; /"Last 5 Minutes"/i "Last 3 Minutes" 3m'"'"' Presentation
cd /
exec /init'
trap 'docker rm -fv "$service"' EXIT
  if ! wait_for_service "$service"; then
  host docker logs "$service" 2>&1 | grep -Ei 'error:|unknown variable|syntax error|permission denied|not allowed|cannot open|illegal' | grep -Eiv 'secret|password|credential|token|key|@' | cut -c1-150 | tail -10 || true
    exit 1
  fi
  host docker exec "$service" perl -00 -ne 'if (/^P:smokeping$/m && /^V:([^\n]+)/m){print "$1\n"}' /lib/apk/db/installed | grep -Fx "${version}-r0" || version_error=1
  host docker exec "$service" sh -ec 'test "$(grep -c "^host = 127.0.0.1$" /config/Targets)" = 3; ! grep -qi cloudflare /config/Targets'
  if [[ $phase == install ]]; then
    host docker exec -u abc "$service" sh -ec 'printf "\n# integration marker\n" >> /config/Targets'
  else
    host docker exec -u abc "$service" grep -qx '# integration marker' /config/Targets
  fi
  host docker exec -u abc "$service" perl -MRRDs -e '
    my $file="/data/Local/Gateway.rrd";
    for (1..100){
      if (-s $file){
        my ($start,$step,$names,$rows)=RRDs::fetch($file,"AVERAGE","-s","-10m");
        my $err=RRDs::error(); die $err if $err;
        my ($index)=grep {$names->[$_] eq "median"} 0..$#$names;
        die "No median series" unless defined $index;
        my @seen=grep {defined $_->[$index] && $_->[$index]>0} @$rows;
        if (@seen >= 20){ print scalar(@seen)," real medians\n";exit 0; }
      }
      sleep 4;
    }
    die "Missing HTTP history for the local web gateway";
  '
python .github/tests/smokeping/scenario.py
test "${version_error:-0}" = 0

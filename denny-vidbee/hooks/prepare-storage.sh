#!/bin/sh
# The old image ran as root; the production image runs as node (UID 1000).
# Only VidBee's own bind mounts are exposed to this one-shot service.
set -eu
downloads=${1:-/data/downloads}
data=${2:-/data/vidbee}
case "$downloads:$data" in
  /:*|*:/|:*) echo 'Refusing unsafe storage roots.' >&2; exit 1 ;;
esac
mkdir -p "$downloads" "$data"
marker="$data/.umbrel-ownership-v1"
if [ ! -f "$marker" ]; then
  chown -R 1000:1000 "$downloads" "$data"
  # Old private cookie files may be mode 0600; ownership is changed, not mode.
  touch "$marker"
  chown 1000:1000 "$marker"
fi

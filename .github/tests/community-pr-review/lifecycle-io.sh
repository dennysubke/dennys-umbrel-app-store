#!/usr/bin/env bash
# Use the running OS mount namespace. Docker's archive/cp API cannot see all
# mounts that systemd creates after container startup (including /tmp and /home).
lifecycle_host_read() {
  timeout 45 docker exec "${host_name:?}" cat -- "$1"
}

lifecycle_host_write() {
  timeout 45 docker exec -i "${host_name:?}" sh -ec 'cat > "$1"' sh "$1"
}

lifecycle_host_json() {
  # Umbreld exits immediately after console.log. A regular file keeps its large
  # JSON responses complete; cat then streams that file from the same namespace.
  timeout 45 docker exec "${host_name:?}" sh -ec '
    output="$(mktemp)"
    result=0
    umbreld client "$@" > "$output" || result=$?
    if [ "$result" -eq 0 ]; then cat "$output" || result=$?; fi
    rm -f -- "$output"
    exit "$result"
  ' sh "$@"
}

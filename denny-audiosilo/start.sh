#!/bin/sh
# Use the one-time setup API instead of printing initial credentials.
set -eu
umask 077
private=$(mktemp -d)
mkfifo "$private/banner"
password=${INITIAL_PASSWORD:?Missing credential}
unset INITIAL_PASSWORD
case "$password" in *'"'*|*'\'*) exit 1 ;; esac
parent=$$
(
  while IFS= read -r line; do
    case "$line" in
      *'/setup#token='*)
        token=${line##*#token=}
        case "$token" in ''|*[!a-zA-Z0-9_-]*) kill -TERM "$parent"; exit 1 ;; esac
        # Shell builtins feed the loopback socket. No secrets in command arguments.
        body=$(printf '{"username":"admin","password":"%s","token":"%s"}' "$password" "$token")
        ok=no
        for attempt in 1 2 3 4 5; do
          reply=$({
            printf 'POST /setup HTTP/1.1\r\nHost: 127.0.0.1:8080\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: %s\r\n\r\n%s' "${#body}" "$body"
            sleep 1
          } | timeout 10 nc 127.0.0.1 8080 2>/dev/null || true)
          case "$reply" in 'HTTP/1.1 201 '*) ok=yes; break ;; esac
          sleep 1
        done
        unset password token body reply
        if [ "$ok" != yes ]; then
          echo 'Initial administrator setup failed' >&2
          kill -TERM "$parent"
          exit 1
        fi
        ;;
    esac
  done < "$private/banner"
) &
unset password
exec audiosilo --data /data --setup > "$private/banner"

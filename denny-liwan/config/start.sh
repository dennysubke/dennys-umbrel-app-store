#!/tools/busybox sh
set -eu
umask 077
# Run migrations and query the user list before starting the HTTP listener.
users=$(/liwan --log-level warn users)
case "$users" in
  *"No users found"*) /liwan --log-level warn add-user admin "${INITIAL_PASSWORD:?}" --admin true ;;
  *"Users:"*) ;;
  *) echo 'Cannot determine first-run state' >&2; exit 1 ;;
esac
unset INITIAL_PASSWORD users
exec /liwan --log-level warn
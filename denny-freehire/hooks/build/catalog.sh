#!/bin/sh
set -eu
cd /app

# Keep retired boards retired. On an interrupted initial import, accept only
# the add-board tool's explicit duplicate response for an already seeded board.
seed() {
    ./add-board --apply --provider=greenhouse --board="$1" --company="$2" > /tmp/board.log 2>&1 ||
        grep -Fq 'already exists (pending or active)' /tmp/board.log ||
        { cat /tmp/board.log >&2; exit 1; }
}
if [ ! -f /state/initialized ]; then
    seed n26 N26
    seed contentful Contentful
    seed grafanalabs 'Grafana Labs'
    seed gitlab GitLab
    seed elastic Elastic
    seed hellofresh HelloFresh
    seed figma Figma
    seed asana Asana
    seed datadog Datadog
    seed stripe Stripe
    touch /state/initialized
fi

case "${FREEHIRE_REFRESH_HOURS:-}" in
    3|6|12|24) hours=$FREEHIRE_REFRESH_HOURS ;;
    *) hours=6 ;;
esac
while :; do
    # Refresh the local index even if one of the remote boards was unavailable.
    failed=0
    ./ingest greenhouse || failed=1
    ./reindex || failed=1
    ./recount-companies && ./reindex-companies || failed=1
    ./rollup-stats || failed=1
    ./build-suggestions || echo 'Suggestions unavailable, retrying on the next refresh' >&2
    if [ "$failed" -eq 0 ]; then
        echo 'Catalogue refreshed'
        touch /tmp/refreshed
        sleep "$((hours * 3600))"
    else
        echo 'Incomplete refresh, retrying in 30 minutes' >&2
        sleep 1800
    fi
done

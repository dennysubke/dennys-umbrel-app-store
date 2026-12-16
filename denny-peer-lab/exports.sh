# Limit the shared token to Peer Lab's internal API.
export APP_DENNY_PEER_LAB_TOKEN="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-peer-lab-api")"

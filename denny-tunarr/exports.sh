# Upstream publishes AMD64 and ARM64 under separate release tags.
case "$(uname -m)" in
  x86_64|amd64) export APP_DENNY_TUNARR_PLATFORM=amd64 ;;
  aarch64|arm64) export APP_DENNY_TUNARR_PLATFORM=arm64 ;;
  *) export APP_DENNY_TUNARR_PLATFORM="" ;;
esac
# Keep the gateway exception narrow. The second secret lets the owner rotate
# player links from Umbrel settings without changing the app's other data.
export APP_DENNY_TUNARR_ROUTE="$(derive_entropy "app-${EXPORTS_APP_ID}-player-path" | cut -c1-32)"
export APP_DENNY_TUNARR_PLAYER="$(derive_entropy "app-${EXPORTS_APP_ID}-player-key")"

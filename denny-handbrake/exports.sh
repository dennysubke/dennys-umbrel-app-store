# The jlesage release only publishes an x86-64 image.
case "$(uname -m)" in
  x86_64|amd64) export APP_DENNY_HANDBRAKE_PLATFORM=amd64 ;;
  aarch64|arm64) export APP_DENNY_HANDBRAKE_PLATFORM=arm64 ;;
  *) echo 'HandBrake requires AMD64 or ARM64.' >&2; return 1 ;;
esac

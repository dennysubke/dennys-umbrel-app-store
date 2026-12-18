# The upstream project publishes separate native images for each platform.
case "$(uname -m)" in
  x86_64|amd64) export APP_DENNY_HOMETWIN3D_ARCH=amd64 ;;
  aarch64|arm64) export APP_DENNY_HOMETWIN3D_ARCH=arm64 ;;
  *) echo 'HomeTwin3D requires AMD64 or ARM64.' >&2; return 1 ;;
esac
# Keep nginx variables intact when Umbrel expands the template.
export APP_DENNY_HOMETWIN3D_DOLLAR='$'

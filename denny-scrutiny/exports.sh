# Sourced by Umbrel. Only expose device nodes smartctl scans on Linux.
export APP_DENNY_SCRUTINY_TOKEN="$(derive_entropy "app-${EXPORTS_APP_ID}-influx-token")"
export APP_DENNY_SCRUTINY_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-influx-password")"

# Build JSON arrays for envsubst. Match whole disks and NVMe controller
# character devices, never partitions, symlinks or arbitrary host paths.
_scrutiny_devices=""
_scrutiny_caps=""
for _scrutiny_node in /dev/sd[a-z] /dev/sd[a-z][a-z] /dev/nvme[0-9] /dev/nvme[1-9][0-9]; do
  [[ ! -L "$_scrutiny_node" ]] || continue
  if [[ "$_scrutiny_node" =~ ^/dev/sd[a-z]{1,2}$ && -b "$_scrutiny_node" ]]; then
    _scrutiny_caps='"SYS_RAWIO"'
  elif [[ "$_scrutiny_node" =~ ^/dev/nvme[0-9]{1,2}$ && -c "$_scrutiny_node" ]]; then
    _scrutiny_caps='"SYS_RAWIO","SYS_ADMIN"'
  else
    continue
  fi
  _scrutiny_devices+="${_scrutiny_devices:+,}\"${_scrutiny_node}:${_scrutiny_node}:r\""
done
export APP_DENNY_SCRUTINY_DEVICES="[${_scrutiny_devices}]"
export APP_DENNY_SCRUTINY_CAPS="[${_scrutiny_caps}]"
unset _scrutiny_devices _scrutiny_caps _scrutiny_node

# Image discovery may run before Umbrel renders templates. In that case
# the collector inherits an empty service with no hardware access.
export APP_DENNY_SCRUTINY_ACCESS=no-drives.yml
if [[ -s "${EXPORTS_APP_DIR}/drive-access.yml" ]]; then
  export APP_DENNY_SCRUTINY_ACCESS=drive-access.yml
fi

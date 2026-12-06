# A read/write character device is needed only for hardware acceleration.
export APP_DENNY_NANOCLAW_ACCEL=/dev/null
export APP_DENNY_NANOCLAW_ACCEL_GID=1000
if [ -c /dev/kvm ]; then
  export APP_DENNY_NANOCLAW_ACCEL=/dev/kvm
  APP_DENNY_NANOCLAW_ACCEL_GID="$(stat -c %g /dev/kvm)"
  export APP_DENNY_NANOCLAW_ACCEL_GID
fi

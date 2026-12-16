#!/usr/bin/env bash
# Runs inside a disposable container with its own /dev, no host disks and no network.
set -euo pipefail
export EXPORTS_APP_ID=denny-scrutiny EXPORTS_APP_DIR=/package
derive_entropy() { printf '%s' "$1"; }
source /package/exports.sh
test "$APP_DENNY_SCRUTINY_DEVICES" = '[]'
test "$APP_DENNY_SCRUTINY_CAPS" = '[]'
test "$APP_DENNY_SCRUTINY_ACCESS" = no-drives.yml
test "$APP_DENNY_SCRUTINY_TOKEN" != "$APP_DENNY_SCRUTINY_PASSWORD"
# Only inspect node types and names. None of the nodes is opened.
mknod /dev/sda b 7 230
mknod /dev/sda1 b 7 231
ln -s /dev/sda /dev/sdb
mknod /dev/sdc c 1 3
mknod /dev/nvme0n1 b 7 232
source /package/exports.sh
test "$APP_DENNY_SCRUTINY_DEVICES" = '["/dev/sda:/dev/sda:r"]'
test "$APP_DENNY_SCRUTINY_CAPS" = '["SYS_RAWIO"]'
mknod /dev/nvme0 c 1 3
mknod /dev/nvme12 c 1 3
source /package/exports.sh
test "$APP_DENNY_SCRUTINY_DEVICES" = '["/dev/sda:/dev/sda:r","/dev/nvme0:/dev/nvme0:r","/dev/nvme12:/dev/nvme12:r"]'
test "$APP_DENNY_SCRUTINY_CAPS" = '["SYS_RAWIO","SYS_ADMIN"]'
printf '%s\n' "$APP_DENNY_SCRUTINY_DEVICES" "$APP_DENNY_SCRUTINY_CAPS"

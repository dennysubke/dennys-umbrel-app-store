#!/bin/sh
set -eu
umask 077
: "${PASSWORD:?Umbrel app password is required}"
package=$(CDPATH='' cd "$(dirname "$0")" && pwd)
command -v ansible-playbook >/dev/null
mkdir -p "$HOME/.ssh" "$HOME/.local/share/code-server/User" "$HOME/Ansible"
chmod 700 "$HOME/.ssh"
if [ ! -e "$HOME/.ansible-initialized" ]; then
  cp -Rn "$package/starter/." "$HOME/Ansible/"
  cp -n "$package/editor/settings.json" "$HOME/.local/share/code-server/User/settings.json"
  touch "$HOME/.ansible-initialized"
fi
exec code-server --config "$package/editor/config.yaml" --app-name Ansible \
  --app-icon "$package/editor/ansible.svg" --cookie-suffix denny-ansible \
  --enable-remote-storage --disable-telemetry --disable-update-check --disable-proxy --disable-file-cache \
  "$HOME/Ansible"

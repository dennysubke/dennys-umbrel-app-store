#!/bin/bash
# The terminal service starts in the NanoClaw checkout.
cd "$(git rev-parse --show-toplevel)" || exit 1
export PATH="$HOME/.local/bin:$PWD/bin:/usr/local/bin:$PATH"
while true; do
  clear
  printf '\n  \033[1;38;5;49mNanoClaw\033[0m   /   Console     %s\n\n' "$(node -p "require('./package.json').version")"
  if [[ -s "$HOME/.nanoclaw-update-available" ]]; then
    revision=$(cat "$HOME/.nanoclaw-update-available")
    if ! git merge-base --is-ancestor "$revision" HEAD 2>/dev/null; then
      printf '  An update is available. Use the upstream /update-nanoclaw assistant.\n\n'
    fi
  fi
  printf '  \033[1m1   Set up NanoClaw\033[0m\n      Choose a model provider and connect a messaging channel.\n\n'
  printf '  \033[1m2   Chat with your agent\033[0m\n      Send a message through the configured CLI channel.\n\n'
  printf '  \033[1m3   List agent groups\033[0m\n      Show the groups registered with this NanoClaw host.\n\n'
  printf '  \033[1m4   Open a shell\033[0m\n      Manage your workspace with ncl and other local tools.\n\n'
  read -rp '  Choose [1–4] › ' choice || exit
  case "$choice" in
    1) bash nanoclaw.sh ;;
    2) pnpm run chat ;;
    3) bin/ncl groups list ;;
    4) bash -i ;;
    *) continue ;;
  esac
  read -rp '  Press Enter to return to the console. ' _ || exit
done

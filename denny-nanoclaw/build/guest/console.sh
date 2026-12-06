#!/bin/bash
cd "$HOME/nanoclaw" || exit 1
export PATH="$HOME/.local/bin:$HOME/nanoclaw/bin:/usr/local/bin:$PATH"
while true; do
  clear
  printf '\033[1;38;5;202mNanoClaw\033[0m  %s\n\n' "$(node -p "require('./package.json').version")"
  printf '  1  Set up NanoClaw\n  2  Chat with your agent\n  3  List agent groups\n  4  Open a shell\n\n'
  read -rp 'Choose [1–4] › ' choice || exit
  case "$choice" in
    1) bash nanoclaw.sh ;;
    2) pnpm run chat ;;
    3) bin/ncl groups list ;;
    4) bash -i ;;
    *) continue ;;
  esac
  read -rp 'Press Enter to return to the console. ' _ || exit
done

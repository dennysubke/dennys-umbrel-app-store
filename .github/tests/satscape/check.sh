#!/usr/bin/env bash
set -euo pipefail

root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p "$root"/{client,server,test}
cp -R denny-satscape/assets/. "$root/client/"
for src in denny-satscape/*.template; do
  # The installer expands environment variables when rendering templates.
  if grep -Eq '\$[{a-zA-Z_]' "$src"; then
    echo "Unexpected environment placeholder in $src" >&2
    exit 1
  fi
  file=$(basename "$src" .template)
  target=client
  if [[ $file == *.mjs ]]; then target=server; fi
  grep -Fq "\${APP_DATA_DIR}/$file:/app/$target/$file:ro" denny-satscape/docker-compose.yml
  cp "$src" "$root/$target/$file"
done
cp .github/tests/satscape/test/*.test.mjs "$root/test/"
echo '{"type":"module"}' > "$root/package.json"
cd "$root"
node --test

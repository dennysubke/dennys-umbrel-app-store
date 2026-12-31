set -eu
if [ ! -f release.7z ]; then test -f public/emulator-js/package.json; exit; fi
printf '%s  release.7z\n' 07d451bc06fa3ad04ab30d9b94eb63ac34ad0babee52d60357b002bde8f3850b | sha256sum -c -
mkdir -p public
7zz x -y -ostaging release.7z >/dev/null
test -s staging/package.json
test -s staging/data/loader.js
test ! -e public/emulator-js
mv staging public/emulator-js
rm release.7z

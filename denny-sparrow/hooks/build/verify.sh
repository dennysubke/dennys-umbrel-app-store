#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
case "$TARGETARCH" in
    amd64) digest=6e85829b1ea24aae758b4a7c2552b2c114d5c7b717483f3fd60e0466254bc708 ;;
    arm64) digest=cd52e4949076d4f2c8e5e6c3ea68ecc52a6c64a704b5d1765a3f23126fadabe2 ;;
    *) echo "Unsupported CPU: $TARGETARCH" >&2; exit 1 ;;
esac
test "$(dpkg --print-architecture)" = "$TARGETARCH"
release="https://github.com/sparrowwallet/sparrow/releases/download/$SPARROW_VERSION"
manifest="sparrow-$SPARROW_VERSION-manifest.txt"
package="sparrowwallet_${SPARROW_VERSION}-1_${TARGETARCH}.deb"
fetch() {
    curl -fsSL --retry 4 --connect-timeout 20 --max-time 900 \
        --proto '=https' --proto-redir '=https' -o "$1" "$release/$1"
}
fetch "$manifest"
fetch "$manifest.asc"
export GNUPGHOME="$work"
gpg --batch --dearmor --output signer.gpg /verify/craigraw.asc
gpg --batch --no-autostart --no-default-keyring --keyring "$work/signer.gpg" \
    --status-fd 1 --verify "$manifest.asc" "$manifest" >status
grep -Fq '[GNUPG:] VALIDSIG D4D0D3202FC06849A257B38DE94618334C674B40 ' status
grep -Fxq "$digest *$package" "$manifest"
fetch "$package"
printf '%s  %s\n' "$digest" "$package" | sha256sum --strict -c -
test "$(dpkg-deb -f "$package" Package)" = sparrowwallet
test "$(dpkg-deb -f "$package" Version)" = "$SPARROW_VERSION-1"
test "$(dpkg-deb -f "$package" Architecture)" = "$TARGETARCH"
# Only unpack the verified desktop payload. There are no package hooks to run.
dpkg-deb -x "$package" extracted
mv extracted/opt/sparrowwallet /opt/sparrowwallet
test -x /opt/sparrowwallet/bin/Sparrow
test -s /opt/sparrowwallet/share/doc/copyright

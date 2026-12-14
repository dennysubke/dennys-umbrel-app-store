#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
case "$TARGETARCH" in
    amd64) suffix=; digest=9e5218e771dacf8b16b262170c747dc842ee4882498d2b90ed7a02c8effb9bad ;;
    arm64) suffix=-arm64; digest=b9bdc4229395fbac913d301e41c94861ce93e4b95cf62730af986a28b5994d09 ;;
    *) echo "Unsupported CPU: $TARGETARCH" >&2; exit 1 ;;
esac
test "$(dpkg --print-architecture)" = "$TARGETARCH"
url="https://github.com/WalletWasabi/WalletWasabi/releases/download/v$WASABI_VERSION/Wasabi-$WASABI_VERSION$suffix.deb"
fetch() {
    curl -fsSL --retry 4 --connect-timeout 20 --max-time 900 \
        --proto '=https' --proto-redir '=https' -o "$2" "$1"
}
fetch "$url" wasabi.deb
fetch "$url.asc" wasabi.deb.asc
fetch "https://raw.githubusercontent.com/WalletWasabi/WalletWasabi/v$WASABI_VERSION/PGP.txt" PGP.txt
printf '%s  wasabi.deb\n' "$digest" | sha256sum --strict -c -
echo '3349976149a723e12849bcd3145ac464723c59a17ba6ec4f29ed2b69115ae2eb  PGP.txt' | sha256sum --strict -c -
export GNUPGHOME="$work"
gpg --batch --dearmor --output signer.gpg PGP.txt
gpg --batch --no-autostart --no-default-keyring --keyring "$work/signer.gpg" \
    --status-fd 1 --verify wasabi.deb.asc wasabi.deb > status
grep -Fq '[GNUPG:] VALIDSIG 6FB3872B5D42292F59920797856348328949861E ' status
test "$(dpkg-deb -f wasabi.deb Architecture)" = "$TARGETARCH"
test "$(dpkg-deb -f wasabi.deb Version)" = "$WASABI_VERSION"
# Extract the verified files without executing Debian maintainer scripts.
dpkg-deb -x wasabi.deb extracted
mv extracted/usr/local/bin/wasabiwallet /opt/wasabi
mv extracted/usr/share/icons/hicolor/256x256/apps/wassabee.png /tmp/wassabee.png
test -x /opt/wasabi/wassabee

#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
url="https://github.com/bisq-network/bisq/releases/download/v$BISQ_VERSION/Bisq-64bit-$BISQ_VERSION.deb"
fetch() {
    curl -fsSL --retry 4 --connect-timeout 20 --max-time 1200 \
        --proto '=https' --proto-redir '=https' -o "$2" "$1"
}
fetch "$url" bisq.deb
fetch "$url.asc" bisq.deb.asc
sha256sum --strict -c - <<'SUMS'
b0320915f187992118e3832d4b06ff55fa6c02be6e18041d185e55566a5ea667  bisq.deb
2c23b88c284e4bc362c19b3b9bc93465909072a04b668a9aa1da73f957a46e95  bisq.deb.asc
SUMS

# Accept only the release signer, even if the key server returns extra keys.
fetch https://bisq.network/pubkey/E222AA02.asc signer.asc
export GNUPGHOME="$work"
gpg --batch --dearmor --output signer.gpg signer.asc
gpg --batch --no-autostart --no-default-keyring --keyring "$work/signer.gpg" --status-fd 1 --verify bisq.deb.asc bisq.deb > status
grep -Fq '[GNUPG:] GOODSIG F806F422E222AA02 ' status
grep -Fq '[GNUPG:] VALIDSIG B493319106CC3D1F252E19CBF806F422E222AA02 ' status
test "$(dpkg-deb -f bisq.deb Architecture)" = amd64
test "$(dpkg-deb -f bisq.deb Version)" = "$BISQ_VERSION-1"
dpkg-deb -x bisq.deb extracted
mv extracted/opt/bisq /opt/bisq
test -x /opt/bisq/bin/Bisq

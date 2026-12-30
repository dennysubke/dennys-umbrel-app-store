#!/bin/sh
set -eu
conf=/config/configs/znc.conf
if [ ! -e "$conf" ]; then
    umask 077
    mkdir -p /config/configs
    pass=$(printf '%s\n%s\n' "$INITIAL_ZNC_PASSWORD" "$INITIAL_ZNC_PASSWORD" | timeout 15 /usr/local/bin/znc --makepass | awk '/^<Pass password>/{on=1} on{print} /^<\/Pass>/{exit}')
    printf '%s\n' "$pass" | grep -q 'Method = Argon2id'
    printf '%s\n' "$pass" | grep -q '^</Pass>'
    cat > "$conf.tmp" <<EOF
Version = 1.10.3
LoadModule = webadmin
LoadModule = corecaps
<Listener web>
    AllowIRC = false
    AllowWeb = true
    IPv4 = true
    IPv6 = false
    Port = 6501
    SSL = false
</Listener>
<Listener irc>
    AllowIRC = true
    AllowWeb = false
    IPv4 = true
    IPv6 = false
    Port = 6697
    SSL = true
</Listener>
<User admin>
    Admin = true
$pass
</User>
EOF
    mv "$conf.tmp" "$conf"
    umask 022
fi
unset INITIAL_ZNC_PASSWORD pass
exec /init

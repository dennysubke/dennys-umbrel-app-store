#!/bin/sh
set -eu

# In 0.35.5 a second HTTP request can run between the database and daemon
# updates during XMPP resource binding. Only the daemon should tear down a
# session. HTTP may authenticate it only after both sides report it active.
bootstrap=/var/www/movim/src/Movim/Bootstrap.php
if grep -Fq '                    $session->delete();' "$bootstrap"; then
    sed -i '/^    private function checkSession()/,/^    }$/ {
        /^            if (\$session) {$/,/^            }$/c\            return $process && $session && $session->active ? $session : null;
    }' "$bootstrap"
fi
login=/var/www/movim/app/Widgets/Login
if ! grep -Fq 'Login.finish = async function' "$login/login.js"; then
    cat /opt/umbrel/movim-login.js >> "$login/login.js"
fi
sed -i "s/'MovimUtils.reloadThis'/'Login.finish'/" "$login/Login.php"

# Two misspelled sound URLs in the stock service worker hit the login router.
sed -i -e 's@/theme/audio/message.message@/theme/audio/message.opus@g' \
       -e 's@/theme/audio/user_left.message@/theme/audio/user_left.opus@g' /var/www/movim/public/movim-sw.js
exec /init

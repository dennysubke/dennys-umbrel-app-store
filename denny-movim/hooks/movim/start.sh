#!/bin/sh
set -eu

# In 0.35.5 a parallel page request can run before XMPP resource binding has finished.
# Keep pending logins unauthenticated and let the daemon expire abandoned attempts.
bootstrap=/var/www/movim/src/Movim/Bootstrap.php
if grep -Fq '                    $session->delete();' "$bootstrap" && ! grep -Fq 'if (!$session->active) return null;' "$bootstrap"; then
    sed -i '/^                    \$session->delete();$/i\                    if (!$session->active) return null;' "$bootstrap"
fi
exec /init

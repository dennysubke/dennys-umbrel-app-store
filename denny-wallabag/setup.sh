#!/bin/sh
set -eu
cd /var/www/wallabag
mkdir -p data/db data/assets web/assets/images
chown nobody:nobody data data/db data/assets web/assets/images
chmod 700 data data/db data/assets
# Nginx serves the optional local images as a different user.
chmod 755 web/assets/images

envsubst < /etc/wallabag/parameters.template.yml > app/config/parameters.yml
# Symfony caches the database path. A reused setup container must re-read it.
rm -rf var/cache/prod
db=data/db/wallabag.sqlite
if [ -s "$db" ]; then
    unset INITIAL_PASSWORD
    exec su -s /bin/sh -c 'php bin/console doctrine:migrations:migrate --env=prod -n' nobody
fi
if [ -e "$db" ] || [ -e data/.initialized ]; then
    echo "Missing or empty wallabag database. Restore the app data before starting." >&2
    exit 1
fi

# Install offline into a separate file. Only publish the database once the
# upstream account has an installation-specific password and a local address.
: "${INITIAL_PASSWORD:?Missing Umbrel app password}"
stage=$(mktemp -d data/db/.install-XXXXXXXX)
trap 'rm -rf "$stage"' EXIT
chown nobody:nobody "$stage"
sed -i "s|data/db/wallabag.sqlite|$stage/wallabag.sqlite|" app/config/parameters.yml
grep -Fq "$stage/wallabag.sqlite" app/config/parameters.yml
su -s /bin/sh -c 'php bin/console wallabag:install --env=prod -n' nobody
su -s /bin/sh -c php nobody <<'PHP'
<?php
require 'vendor/autoload.php';
$kernel = new AppKernel('prod', false);
$kernel->boot();
$users = $kernel->getContainer()->get('fos_user.user_manager');
$admin = $users->findUserByUsername('wallabag');
$password = getenv('INITIAL_PASSWORD');
if (!$admin || !$password || $password === 'wallabag') {
    throw new RuntimeException('Cannot initialize the wallabag administrator');
}
$admin->setEmail('wallabag@umbrel.invalid');
$admin->setPlainPassword($password);
$users->updateUser($admin);
PHP
test -s "$stage/wallabag.sqlite"
mv "$stage/wallabag.sqlite" "$db"
touch data/.initialized

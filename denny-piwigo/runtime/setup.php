<?php
// Run the bundled installer locally, before opening the HTTP listener.
if (PHP_SAPI !== 'cli') {
    exit(1);
}
umask(0077);
$ready = false;
register_shutdown_function(static function () use (&$ready) {
    if (!$ready) {
        fwrite(STDERR, "Piwigo setup incomplete. Check the gallery and database together.\n");
        exit(1);
    }
});
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli('db', 'piwigo', getenv('DATABASE_PASSWORD'), 'piwigo');
$dbFile = 'local/config/database.inc.php';
if (file_exists('.installing')) {
    exit(1);
}
if (is_file($dbFile)) {
    // Never reset an owner or replace a missing database on a restored volume.
    $ready = $db->query('SELECT id FROM piwigo_users LIMIT 1')->num_rows === 1;
    exit($ready ? 0 : 1);
}
if ($db->query('SHOW TABLES')->num_rows || !getenv('INITIAL_PASSWORD')) {
    exit(1);
}

if (!touch('.installing') || !copy(__DIR__.'/config.inc.php', 'local/config/config.inc.php')) {
    exit(1);
}
$_SERVER += [
    'HTTP_HOST' => 'localhost', 'SERVER_NAME' => 'localhost', 'SERVER_PORT' => '443',
    'REMOTE_ADDR' => '127.0.0.1', 'HTTPS' => 'on', 'REQUEST_METHOD' => 'POST',
    'REQUEST_URI' => '/install.php', 'HTTP_USER_AGENT' => 'Umbrel',
];
$_SERVER['SCRIPT_NAME'] = $_SERVER['PHP_SELF'] = '/install.php';
$_GET = ['language' => 'en_UK'];
// The installer uses a legacy hash until first login. Only use a temporary
// random value there and store the actual password with Piwigo's native hasher.
$temporary = bin2hex(random_bytes(32));
$_POST = [
    'install' => '1', 'prefix' => 'piwigo_', 'dbhost' => 'db',
    'dbuser' => 'piwigo', 'dbpasswd' => getenv('DATABASE_PASSWORD'), 'dbname' => 'piwigo',
    'admin_name' => 'admin', 'admin_mail' => 'admin@piwigo.invalid',
    'admin_pass1' => $temporary, 'admin_pass2' => $temporary,
];
// The installer renders a page intended for the browser. Discard its output.
ob_start(static fn($html) => '');
require './install.php';
ob_end_clean();
if (!empty($errors) || !is_file($dbFile) || !chmod($dbFile, 0600)) {
    exit(1);
}
session_write_close();
$statement = $db->prepare('UPDATE piwigo_users SET password = ? WHERE id = 1');
$statement->execute([pwg_password_hash(getenv('INITIAL_PASSWORD'))]);
if ($statement->affected_rows !== 1) {
    exit(1);
}
$db->query('DELETE FROM piwigo_sessions');
conf_update_param('allow_user_registration', false);
conf_update_param('gallery_title', 'Piwigo');
conf_update_param('page_banner', '<h1>%gallery_title%</h1>');
$ready = unlink('.installing');

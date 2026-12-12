<?php
declare(strict_types=1);

// Only loaded by PHP-FPM in public/install on a fresh instance. Leave native
// session and CSRF checks, account creation and key generation to TeamPass.
$script = $_SERVER['SCRIPT_NAME'];
if ($script === '/install/install.php') {
    // The wizard stores the form values in the browser between steps. Show
    // only a placeholder here and bind the actual connection server-side.
    ob_start(static function (string $html): string {
        return strtr($html, [
            'Please provide the database information on which Teampass will be installed.' =>
                'Umbrel manages this database. Select Start to check the connection.',
            'id="db_host" class="ui-widget" value=""' => 'id="db_host" readonly value="db"',
            'id="db_bdd" class="ui-widget" value=""' => 'id="db_bdd" readonly value="teampass"',
            'id="db_login" class="ui-widget" value=""' => 'id="db_login" readonly value="teampass"',
            'id="db_pw" class="ui-widget" value=""' => 'id="db_pw" readonly autocomplete="off" value="managed-by-umbrel"',
            'id="db_port"' => 'id="db_port" readonly',
            'id="tbl_prefix"' => 'id="tbl_prefix" readonly',
            'id="absolute_path"' => 'id="absolute_path" readonly',
            'id="url_path"' => 'id="url_path" readonly',
        ]);
    });
} elseif (preg_match('~^/install/install-steps/run\.step[3-6]\.php$~D', $script)) {
    // Never use the browser's host, port or path with a server-side password.
    $_POST['dbHost'] = getenv('DB_HOST');
    $_POST['dbPort'] = getenv('DB_PORT');
    $_POST['dbName'] = getenv('DB_NAME');
    $_POST['dbLogin'] = getenv('DB_USER');
    $_POST['dbPw'] = getenv('DB_PASSWORD');
    $_POST['tablePrefix'] = 'teampass_';
    $_POST['teampassAbsolutePath'] = $_SERVER['DOCUMENT_ROOT'] . '/';
    $_POST['teampassUrl'] = getenv('TEAMPASS_URL') . '/';
}

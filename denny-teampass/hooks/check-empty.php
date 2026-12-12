<?php
declare(strict_types=1);

$db = new mysqli(getenv('DB_HOST'), getenv('DB_USER'), getenv('DB_PASSWORD'), getenv('DB_NAME'), (int) getenv('DB_PORT'));
// The wizard creates only _install until the owner starts creating tables.
// It is safe to re-enter that preparatory stage after an interruption.
$tables = $db->query("SELECT 1 FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name != '_install' LIMIT 1");
if ($tables->num_rows > 0 || glob('secrets/*') !== [] || is_file('storage/config/csrfp.config.php')) {
    fwrite(STDERR, "TeamPass settings are missing but existing data was found. Check the installation or restore a complete backup.\n");
    exit(1);
}

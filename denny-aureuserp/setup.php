<?php
// Never reinstall over an existing database or pass the owner password in argv.
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\DB;

chdir('/var/www/aureuserp');
require 'vendor/autoload.php';
$app = require 'bootstrap/app.php';
$kernel = $app->make(Kernel::class);
$kernel->bootstrap();
if (DB::select('SHOW TABLES')) {
    throw new RuntimeException('Nonempty database without installation marker. Restore matching storage.');
}
$result = $kernel->call('erp:install', [
    '--admin-name' => 'Administrator',
    '--admin-email' => 'admin@example.org',
    '--admin-password' => getenv('BOOTSTRAP_PASSWORD'),
    '--currency' => 'USD',
    '--no-interaction' => true,
]);
if ($result !== 0 || !is_file('storage/installed')) {
    throw new RuntimeException('Initial ERP installation did not complete.');
}

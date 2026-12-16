<?php
// SPDX-License-Identifier: AGPL-3.0-only
declare(strict_types=1);

use App\Application;
use App\Error\Exception\ValidationException;
use App\Model\Dto\RegistrationOriginDto;
use App\Model\Entity\AuthenticationToken;
use App\Model\Entity\Role;
use App\Utility\UserAccessControl;
use Cake\ORM\TableRegistry;

header('Cache-Control: no-store');
header('Referrer-Policy: same-origin');
header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'");
header('X-Content-Type-Options: nosniff');

function field(string $name): string {
    return is_string($_POST[$name] ?? null) ? trim($_POST[$name]) : '';
}
function stopSetup(int $status, string $message): never {
    http_response_code($status);
    exit($message);
}
function redirectTo(string $path): never {
    header("Location: $path", true, 303);
    exit;
}

$base = getenv('APP_FULL_BASE_URL');
$method = $_SERVER['REQUEST_METHOD'];
if (!$base || $base !== 'https://' . $_SERVER['HTTP_HOST'] || ($_SERVER['HTTPS'] ?? '') !== 'on') {
    stopSetup(421, 'Use the local HTTPS address shown by Umbrel.');
}
if (!in_array($method, ['GET', 'POST'], true)) {
    stopSetup(405, 'Open Passbolt from the Umbrel dashboard.');
}
if ($method === 'POST') {
    $expected = getenv('UMBREL_SETUP_DIGEST');
    if (($_SERVER['HTTP_ORIGIN'] ?? '') !== $base || !$expected ||
        !hash_equals($expected, hash('sha256', field('code')))) {
        stopSetup(403, 'Go back and check the setup code in the Passbolt app settings on Umbrel.');
    }
}

try {
    require '/usr/share/php/passbolt/vendor/autoload.php';
    $app = new Application('/etc/passbolt');
    $app->bootstrap();
    $app->pluginBootstrap();

    // Serialize the check and registration across PHP-FPM workers.
    $lock = fopen('/tmp/umbrel-first-user.lock', 'c');
    if (!$lock || !flock($lock, LOCK_EX)) {
        stopSetup(503, 'Setup is busy. Please try again.');
    }

    $tables = TableRegistry::getTableLocator();
    $users = $tables->get('Users');
    $admin = $tables->get('Roles')->getIdByName(Role::ADMIN);
    $rows = $users->find()->limit(2)->all()->toList();
    $user = $rows[0] ?? null;
    // Never reopen onboarding for a populated vault, including soft-deleted users.
    if ($user && (count($rows) !== 1 || $user->active || $user->deleted ||
        $user->disabled !== null || $user->role_id !== $admin)) {
        redirectTo('/');
    }

    if ($method === 'POST') {
        $email = field('email');
        if (!$user) {
            // Use the same registration service and validation as Passbolt's register_user.
            $user = $users->getConnection()->transactional(fn() => $users->register([
                'username' => $email,
                'role_id' => $admin,
                'profile' => ['first_name' => field('first'), 'last_name' => field('last')],
            ], RegistrationOriginDto::SOURCE_CLI, new UserAccessControl(Role::ADMIN)));
        } elseif (!hash_equals($user->username, $email)) {
            stopSetup(409, 'Setup has already started. Go back and enter the original email address.');
        }

        $tokens = $tables->get('AuthenticationTokens');
        $token = $tokens->getByUserId($user->id, AuthenticationToken::TYPE_REGISTER);
        if (!$token || $token->isExpired()) {
            $token = $tokens->generate($user->id, AuthenticationToken::TYPE_REGISTER, null,
                RegistrationOriginDto::buildTokenData(RegistrationOriginDto::SOURCE_CLI));
        }
        redirectTo('/setup/start/' . rawurlencode($user->id) . '/' . rawurlencode($token->token));
    }
    flock($lock, LOCK_UN);
} catch (ValidationException $e) {
    stopSetup(422, 'Go back and check your name and email address.');
} catch (Throwable $e) {
    // Omit arguments, form data, tokens, and database connection details.
    error_log('Passbolt setup failed. ' . get_class($e) . ' at ' . basename($e->getFile()) . ' line ' . $e->getLine());
    stopSetup(503, 'Passbolt is not ready yet. Wait a moment and reopen it from Umbrel.');
}
?>
<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Set up Passbolt on Umbrel</title>
<style>
*{box-sizing:border-box}body{margin:0;padding:24px 16px;min-height:100vh;display:grid;place-items:center;background:#f6f7fa;color:#19212d;font:16px/1.5 system-ui,sans-serif}
main{width:min(100%,476px);padding:clamp(20px,5vw,36px);background:white;box-shadow:0 10px 40px #1c26300d;border:1px solid #e3e5e9;border-radius:20px}
img{display:block;width:128px}h1{font-size:26px;line-height:1.2;letter-spacing:-.7px;margin:26px 0 12px}
p{color:#515c6b;margin:0 0 18px;font-size:15px}label{display:block;font-size:14px;font-weight:600;margin:0 0 16px}
input,button{width:100%;font:inherit;border:1px solid #c2c8d1;padding:11px 12px;border-radius:8px}input{display:block;margin-top:5px;font-weight:400;font-size:16px}
input:focus{outline:2px solid #2376dc}button{background:#1665c0;color:white;cursor:pointer;font-weight:600;border:0}button:hover{background:#104f98}
.names{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}small{display:block;color:#515c6b;margin-top:18px}
</style>
<main>
<img src="/img/logo/logo.svg" alt="Passbolt">
<h1><?= $user ? 'Finish setting up Passbolt' : 'Create the first administrator' ?></h1>
<p><?= $user ? 'Enter the same email address you used to start setup.' : 'Use your own email address. You’ll create your personal key and passphrase in the Passbolt browser extension.' ?></p>
<form action="/umbrel-setup" method="post">
<?php if (!$user): ?>
<div class="names">
<label>First name<input name="first" autocomplete="given-name" maxlength="50" required></label>
<label>Last name<input name="last" autocomplete="family-name" maxlength="50" required></label>
</div>
<?php endif; ?>
<label>Email address<input name="email" type="email" autocomplete="email" maxlength="255" required></label>
<label>Setup code<input type="password" name="code" autocomplete="off" required aria-describedby="hint"></label>
<p id="hint">Copy the password shown in Passbolt’s app settings on Umbrel.</p>
<button>Continue to Passbolt</button>
</form>
<small>Save your recovery kit somewhere safe, separate from your Umbrel.</small>
</main></html>

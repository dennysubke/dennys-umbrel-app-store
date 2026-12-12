<?php

use App\Models\Role;
use App\Models\Setting;
use App\Models\User;
use App\Providers\SettingsProvider;
use Database\Seeders\CustomPropertySeeder;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\DB;

require '/app/vendor/autoload.php';
$app = require '/app/bootstrap/app.php';
$app->make(Kernel::class)->bootstrap();

// The web server and worker start only after the first setup commits.
DB::transaction(function () {
    $settings = Setting::whereNull('settingable_type');
    $url = (clone $settings)->where('key', 'app_url')->firstOrFail();
    $previous = (clone $settings)->where('key', 'umbrel_lan_url')->first();
    $origin = getenv('APP_URL');

    if (!$previous && !User::exists()) {
        $password = getenv('UMBREL_ADMIN_PASSWORD');
        if (!$password) {
            throw new RuntimeException('Missing Umbrel app password');
        }

        (new CustomPropertySeeder())->run();
        (clone $settings)->where('key', 'registration_disabled')->firstOrFail()->update(['value' => true]);
        Setting::create([
            'key' => 'trusted_proxies',
            'type' => 'array',
            'value' => ['10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'],
        ]);
        User::create([
            'first_name' => 'Umbrel',
            'last_name' => 'Admin',
            'email' => 'admin@paymenter.local',
            'email_verified_at' => now(),
            'password' => $password,
            'role_id' => Role::where('name', 'admin')->firstOrFail()->id,
        ]);
    }

    // Follow device renames, but leave a custom public URL alone.
    if ($url->value === ($previous?->value ?? 'http://localhost')) {
        $url->update(['value' => $origin]);
    }
    $settings->updateOrCreate(['key' => 'umbrel_lan_url'], ['value' => $origin]);
});
SettingsProvider::flushCache();

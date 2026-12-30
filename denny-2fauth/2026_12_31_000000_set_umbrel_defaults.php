<?php

// SPDX-License-Identifier: AGPL-3.0-only
// One-time defaults for a new Umbrel installation. Keep the upstream entrypoint.
use App\Facades\Settings;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Support\Facades\DB;

return new class extends Migration
{
    public function up(): void
    {
        // Never transform existing data or overwrite a restored administrator's settings.
        foreach (['users', 'twofaccounts', 'icons', 'options'] as $table) {
            if (DB::table($table)->exists()) {
                return;
            }
        }

        DB::transaction(function () {
            Settings::set('useEncryption', true);
            Settings::set('enforceStrongPasswords', true);
            Settings::set('checkForUpdate', false);
        });
    }
};

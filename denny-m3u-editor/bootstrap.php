<?php
// m3u editor by sparkison and contributors, https://github.com/m3ue/m3u-editor/tree/v0.14.15 | CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/ | Squared icon, cropped and framed screenshots and adapted first-user migration under the same license.

use App\Models\User;
use Illuminate\Database\Migrations\Migration;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        $user = User::query()->where('name', 'admin')->first();
        if (! $user) {
            $credential = getenv('INITIAL_ADMIN_PASSWORD');
            if (!$credential || strlen($credential) < 8) {
                throw new RuntimeException('Missing Umbrel credential');
            }
            User::query()->create([
                'name' => 'admin',
                'email' => 'admin@test.com',
                'password' => bcrypt($credential),
            ]);
        }
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void {}
};
<?php
use App\Enums\Statuses;
use App\Models\Product;
use App\Models\Store;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Artisan;

require '/app/vendor/autoload.php';
$app = require '/app/bootstrap/app.php';
$app->make(Kernel::class)->bootstrap();

if (config('affiliates.enabled') || config('price_buddy.allow_private_scrape_hosts') ||
    config('price_buddy.scraper_api_url') !== 'http://scraper:3000') {
    throw new RuntimeException('Unexpected scraper settings');
}
$admin = User::where('email', 'admin@example.com')->where('role', 'admin')->sole();
if (getenv('PHASE') === 'install') {
    $store = Store::firstOrFail();
    $item = Product::create([
        'title' => 'Umbrel Desk Lamp', 'user_id' => $admin->id,
        'status' => Statuses::Published, 'notify_price' => 20, 'paused' => true,
    ]);
    $listing = $item->urls()->create([
        'url' => 'https://example.com/fixture-lamp', 'store_id' => $store->id, 'price_factor' => 1,
    ]);
    foreach ([29.95, 19.95] as $i => $price) {
        $listing->prices()->create([
            'store_id' => $store->id, 'price' => $price, 'unit_price' => $price,
            'price_factor' => 1, 'created_at' => now()->subDays(2 - $i),
        ]);
    }
    // Ask the real worker to rebuild the product cache from the two recorded prices.
    $item->forceFill(['price_cache' => []])->saveQuietly();
    Artisan::queue('buddy:regenerate-price-cache');
    for ($i = 0; $i < 25 && empty($item->refresh()->price_cache); $i++) {
        sleep(1);
    }
    if (empty($item->refresh()->price_cache)) {
        throw new RuntimeException('The background job did not rebuild the price cache');
    }
    echo "Verified price cache rebuild through the queue worker\n";
    file_put_contents(storage_path('app/private/persistence'), encrypt('Desk lamp'));
}
$item = Product::where('user_id', $admin->id)->where('title', 'Umbrel Desk Lamp')->sole();
if ($item->urls()->sole()->prices()->count() !== 2 || (float) $item->notify_price !== 20.0 ||
    decrypt(file_get_contents(storage_path('app/private/persistence'))) !== 'Desk lamp') {
    throw new RuntimeException('Price history, alert or application key changed');
}
echo "Verified price history, target and encrypted storage\n";

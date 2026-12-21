# PriceBuddy on Umbrel

[PriceBuddy](https://github.com/jez500/pricebuddy) checks online listings, compares stores and tracks the prices you care about. This package runs on AMD64 and ARM64. It includes a MySQL database and a browser service for listings that need JavaScript.

## First use

1. Open PriceBuddy from Umbrel over HTTPS. Sign in with `admin@example.com` and the app password under **Default credentials** in Umbrel.
2. Open **Users**, edit the administrator and replace the placeholder email and initial password. Save your new credentials. Umbrel continues to show the original password.
3. Choose the price locale and currency under **Settings → General** before adding products. To update existing stores, select them under **Stores** and use **Set locale and currency**.
4. Choose **Add product**, paste a public product URL and check the detected price. Add additional listings for that product to compare shops. Set a target price or a percentage drop.
5. For external alerts, configure a service under **Settings → Notifications**, then enable it on your user account. Email delivery requires your own SMTP settings.

## Settings and access

- Umbrel serves the app through its authenticated proxy on port 53844. Leave **Require Umbrel login** enabled. Tools that only send an API key, including external integrations, may encounter the Umbrel login page.
- Set `APP_LOCALE` to `de` for German in Umbrel's app settings. The default interface language is English. This setting is independent of the store locale.
- Scheduled checks use UTC by default. Set `APP_TIMEZONE` to an IANA time zone such as `Europe/Berlin` for local schedules. You can set the frequency in PriceBuddy.
- PriceBuddy's optional affiliate codes are disabled by default. You can opt in with `AFFILIATE_ENABLED`.
- Check a store's terms and use reasonable intervals. Some shops require custom selectors or block automated requests. Browser checks need extra memory. Private network URLs are disabled in PriceBuddy.

## Data and updates

MySQL stores products, price history, accounts and settings under `data/mysql`. Application files live under `data/storage`. Stop the app before a manual file backup and keep both directories together. Retain your Umbrel recovery information. The Laravel key and database passwords are derived from Umbrel secrets.

An isolated initialization container applies migrations and seeds the first account once. The web service runs Apache, Laravel's scheduler and queue worker. MySQL and the browser have no published ports. The browser has its own network without database access. A first installation can take several minutes while the images download and the database starts.

See the [PriceBuddy documentation](https://pricebuddy.jez.me/), [store configuration](https://pricebuddy.jez.me/stores.html) and [package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues).

## Browser service

PriceBuddy's default HTTP checks work without JavaScript. For stores that render their price in a browser, select the API scraper. This package runs [Scrapper](https://github.com/c4software/scrapper/tree/d13980238aa3414bfa1d518740c7e6bb6312238d) in a native Microsoft Playwright 1.65.3 image on both architectures. The SeleniumBase image in PriceBuddy's example could not start its Chrome driver on ARM64.

The first installation downloads the pinned source from GitHub and checksummed Python wheels from PyPI. Allow a few gigabytes of free space for the container images. Subsequent starts reuse the runtime under `data/scrapper` unless the revision, architecture or dependency lock changes. This runtime is disposable and contains no watchlist data.

The internal adapter returns the rendered page at PriceBuddy's expected endpoint. It skips article extraction and disables the second copy of page data normally saved by Scrapper. Two pages can be rendered at once. The browser has read-only access to its runtime and no access to the MySQL network or application files.

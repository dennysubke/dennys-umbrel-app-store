# CryptPad on Umbrel

An all-in-one encrypted workspace for your team

Install **CryptPad** from Denny’s Community Store. The app ID is `denny-cryptpad` and the web port is `3790`.

## Open your workspace

On the device you use for CryptPad, open your Umbrel dashboard and go to **Settings → Advanced settings → Network**. Under **HTTPS access**, select **How to use HTTPS → Advanced certificate settings**. Choose your platform under **Set up on** and follow the instructions to trust your own Umbrel’s certificate. Restart your browser and open the CryptPad tile. On a typical home network the main address is `https://umbrel.local:3790` and the sandbox uses the Umbrel’s LAN IPv4 address on port `3790`. Both addresses must be reachable from each collaborator’s device. If the LAN address changes, restart the app. A DHCP reservation keeps the address stable.

For the first administrator, open the CryptPad app logs in Umbrel and visit the private `/install/#…` link printed by the `cryptpad` service. Keep that link private. The setup wizard lets you create the administrator, choose apps and set registration policy. The instance checkup lives at `/checkup/` on the main address.

### A new document opens a gray error page

If the main page opens but the editor fails, open `https://<umbrel-lan-ip>:3790/api/config` in a separate tab on the same device. Use the IP shown in the error. A working endpoint displays configuration text.

- A certificate warning such as `NET::ERR_CERT_AUTHORITY_INVALID` means the browser does not trust the sandbox connection. Follow the certificate steps above. On Windows, import `umbrel-local-ca.crt` from your own Umbrel into **Trusted Root Certification Authorities**, then fully restart Chrome.
- A timeout or connection refusal points to a connectivity issue. Check the current IPv4 address in Umbrel’s network settings and confirm that the client can reach it on port `3790`. Restart CryptPad if the Umbrel’s address has changed.
- If the configuration text opens without a warning and the editor still fails, open `/checkup/` on the main CryptPad address to see which check fails.

[Umbrel HTTPS and certificate instructions](https://umbrel.com/support/basics/accessing-your-umbrel-over-https)

### A document stops at “Load drive”

Update CryptPad in the Community Store, close the old tabs and open the document again. Starting with package `2026.10.2-umbrel.1`, the local Umbrel gateway uses CryptPad’s built-in in-page store. This also applies if you entered your Umbrel hostname and LAN IP manually. Each tab makes its own encrypted drive connection. With two separate custom HTTPS domains, tabs share a background worker when available. If it cannot start, CryptPad tries a dedicated worker and then the in-page store.

## Use your own domains

In the app’s Umbrel settings, set `CRYPTPAD_MAIN_URL` and `CRYPTPAD_SANDBOX_URL` to two distinct HTTPS hostnames, such as `https://pad.example.com` and `https://sandbox.example.com`. Configure DNS and trusted certificates for both. Route both domains at the root path to `http://denny-cryptpad_cryptpad_1:3000` from the Umbrel Docker network or to `http://<umbrel-lan-ip>:3790` from a LAN reverse proxy. Forward WebSocket upgrades on the same route. Save the settings and open the main address. Keep the two hostnames stable so shared links continue to work. Collaborators use CryptPad’s own access controls. An additional Umbrel login on the app gateway would also intercept the sandbox iframe.

[CryptPad installation and domain configuration](https://docs.cryptpad.org/en/admin_guide/installation.html)

## Optional Office editors

Rich text, Markdown, forms, Kanban and whiteboards are available on a fresh install. To add the Office document, spreadsheet and presentation editors, review the upstream licenses and select `CPAD_INSTALL_OFFICE=yes` in the app settings. The first download takes several minutes and needs several gigabytes of free space. Later starts reuse the installed editor files. `no` skips installation and updates. It keeps existing editor files.

[Upstream Office integration and licenses](https://github.com/cryptpad/cryptpad/tree/2026.10.2/www/common/onlyoffice) · [Euro-Office license](https://github.com/Euro-Office/web-apps/blob/main/LICENSE.txt) · [ONLYOFFICE license](https://github.com/ONLYOFFICE/web-apps/blob/master/LICENSE.txt)

## Data and preview upgrades

Back up the complete app data root, including `files` (documents), `blob` (uploads), `block` (login blocks), `app_data` (instance state), `customize` (including the login salt) and the two `onlyoffice-*` folders. New installations create a per-instance login salt. Restoring the original salt is necessary for existing credentials to work.

**Before updating the 2024 preview**, export important documents and back up the entire app directory. Its stock config pointed `filePath` at `/cryptpad/files`, outside the persistent mount. If you used that preview, inspect the **running old container** before Umbrel recreates it. If that path contains documents, save a copy with `docker cp denny-cryptpad_cryptpad_1:/cryptpad/files/. ./cryptpad-preview-files/`. Reconcile that copy with the app’s `data/files/` directory before starting the new version. Documents held only in an already removed container require a backup. Keep a copy of any custom `config/config.js` and reapply site-specific settings as needed.

The package keeps the preview’s bind-mounted data paths and imports existing customizations into `data/customize` on first start. An existing customized `application_config.js` takes precedence over a newly generated login salt. When an older Office installation is present, preserve its editor versions and `onlyoffice-conf` settings for legacy documents.

[Upstream upgrade notes](https://github.com/cryptpad/cryptpad/blob/2026.10.2/CHANGELOG.md)

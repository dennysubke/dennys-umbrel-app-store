# Passbolt Community Edition on Umbrel

Store passwords and share them with individuals or groups using [Passbolt](https://www.passbolt.com/). This community package uses the official non-root Passbolt CE image and MariaDB. It serves the web application and API over local HTTPS on port **18479**.

## Create the first account

1. On a computer, open the Umbrel dashboard through its local hostname. Set up trust for your Umbrel’s local HTTPS certificate in the browser you plan to use. Check that the device clock is correct.
2. Install Passbolt. Copy the generated password from its app settings in Umbrel and open the app from the home screen. The first launch can take a few minutes while the server generates keys.
3. Enter your name, email and the generated setup code. If interrupted, reopen Passbolt from the dashboard with the same email and code. Only the first pending administrator can resume setup.
4. Follow the [Passbolt extension setup](https://www.passbolt.com/docs/user/quickstart/browser/first-setup/). Choose your own passphrase and keep the downloaded recovery kit offline. Store your passphrase separately. The Umbrel code stops working for setup once you activate the account.
5. Under **Organisation settings → Email server**, [configure SMTP](https://www.passbolt.com/docs/admin/emails/email-server/) and send a test email before inviting teammates. Email delivery is also needed for normal account recovery. Each person still needs their own recovery kit and passphrase.

## Connect a team

Share the base address with your team, typically `https://umbrel.local:18479`. Replace `umbrel.local` with your Umbrel’s actual local hostname. Each device needs to resolve that name and trust the local certificate. Keep this address stable after setup. A [domain change](https://www.passbolt.com/docs/hosting/fqdn/) can require reconnecting the extension.

The dashboard opens `/umbrel-setup`, which requires Umbrel access and redirects to Passbolt after activation. Team members use their own Passbolt accounts at the base address. The login page and API are reachable without an Umbrel account. Keep the service on a trusted LAN and only run trusted apps on the same hostname. Avoid forwarding the port to the internet. This package expects the local HTTPS address for extension setup, sign-in and invitation links.

## Backup and recovery

Back up the complete app data through Umbrel. For a manual file copy, stop the app first and keep the matching database, GPG server key pair and JWT keys together. They are stored under `data/mariadb`, `data/gpg` and `data/jwt`. Preserve the original Umbrel’s backup and recovery information because the database credentials and application salt are derived from it. Keep backups encrypted and test a restore before relying on them.

The server backup cannot replace a user’s recovery kit. Avoid posting setup links, codes, keys or unedited logs in issues.

[Server source](https://github.com/passbolt/passbolt_api) · [Docker image](https://github.com/passbolt/passbolt_docker) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

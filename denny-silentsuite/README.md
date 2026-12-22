# SilentSuite on Umbrel

[SilentSuite 0.5.27-beta](https://github.com/silentsuite-io/silentsuite/releases/tag/v0.5.27-beta) combines a calendar, task lists, contacts and optional Markdown notes. This package runs the self-hosted web client and Etebase sync server on your Umbrel. It supports AMD64 and ARM64.

## Update an existing installation

[Back up the app data](#storage-and-recovery) before updating. Install the update from the Umbrel App Store and let the sync server finish its database migrations. Open the same HTTPS address and use your existing account. You only need the installation password to register a new account.

The web app can renew an expired sync session automatically. Update Android and the desktop Bridge separately to use session renewal on those clients. Signing out or revoking a device still requires a new sign-in.

## Create your account

1. Install SilentSuite from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store) on umbrelOS 2.0 or later. Trust your Umbrel’s local HTTPS certificate on each device.
2. Copy the generated app password shown by Umbrel. Open SilentSuite from your dashboard. For a device named `umbrel.local` the address is `https://umbrel.local:13042`.
3. Choose **Sign up**. Enter and confirm your email and a new, unique account password. Paste the generated app password into **Installation password**. Leave the server address in Advanced Settings empty to use this Umbrel.
4. Choose **Continue for free**, continue through setup and acknowledge the password recovery warning. For later logins use your email and personal account password.

**Save the account password in a password manager.** SilentSuite cannot reset it or recover encrypted records for you. The Umbrel app password authorizes new registrations. It cannot unlock an existing account. Keep both passwords private.

## Bring your data

In **Settings → Import**, choose a destination and review the preview before importing. Calendars accept ICS, task lists accept ICS or CSV and address books accept VCF. Switch on Markdown notes under **Settings → Experimental** if desired. Keep a separate copy of the original files while using the beta.

For an Android client or the [desktop DAV Bridge](https://docs.silentsuite.io/user-guide/apps/dav-bridge), first create your account in the web app. Use the same HTTPS origin, including the port, as the custom server. The device needs network access, working hostname resolution and a client that accepts the certificate. If a client rejects the local CA, use an HTTPS endpoint it trusts. Keep certificate verification enabled. The Bridge runs on your desktop and provides local CalDAV and CardDAV access.

## Access and settings

Keep **Require Umbrel login** enabled. Web pages, installation authorization and signup require Umbrel access by default. Specific Etebase routes accept clients without an Umbrel cookie so they can sign in and sync with their SilentSuite credentials. Avoid forwarding the app port to the public internet.

- Set `ETEBASE_DISABLE_SIGNUP` to `true` in Umbrel after registering everyone who needs access. Returning it to `false` still requires the installation password.
- To allow experimental two-factor setup, update all clients first. Set `ETEBASE_MFA_ENROLLMENT_ENABLED` to `true` in Umbrel, then follow the two-factor setup in SilentSuite and save the recovery codes offline. Turning the setting off stops new enrollments. Existing accounts keep their second factor.
- The upstream onboarding mentions an admin panel. This package leaves Django administration and external sharing disabled. It creates no Django superuser. No hosted account, subscription or email server is required.

## Storage and recovery

PostgreSQL 16 stores accounts and encrypted records in `data/postgres`. The Django secret and uploaded content live in `data/server`. Back up both together and keep your Umbrel recovery information safe. Stop the app before a manual filesystem copy. Restore the complete app data with the original Umbrel secrets. A new Umbrel seed changes the derived database credentials, registration key and two-factor encryption key. Backups cannot replace your account password.

The package follows [SilentSuite’s Umbrel integration](https://github.com/silentsuite-io/silentsuite/tree/v0.5.27-beta/self-host/umbrel/silentsuite) and uses the [release image manifest](https://github.com/silentsuite-io/silentsuite/releases/download/v0.5.27-beta/umbrel-images.json). Nginx keeps the UI and API on one origin. The sync server uses a dedicated PostgreSQL role and a temporary configuration file. No service publishes an extra host port.

[Upstream source and AGPL license](https://github.com/silentsuite-io/silentsuite/tree/v0.5.27-beta) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

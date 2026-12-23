# Tamari on Umbrel

A recipe manager with a meal planner and shopping lists

## First use

1. Open Tamari from your Umbrel home screen. Trust the Umbrel HTTPS certificate on each device and keep **Require Umbrel login** enabled. The proxy uses port `28425`.
2. Select **Register**, enter your email address and choose a password. Then sign in with that account. There is no shared default password. You can register without an email server.
3. Create an account for each person who needs a separate cookbook. In Tamari's **Umbrel app settings**, set `REG_DISABLED` to `True` to close registration. You can set it back to `False` to add another account. Set `TZ` to your local time zone, such as `Europe/Berlin`, so the meal planner changes days at local midnight.

Add a recipe with the **+** button in **My Recipes**. Enter the ingredients on separate lines so each gets its own shopping list entry. Open the saved recipe, choose **Schedule** to pick a date, then **Add Items to Shopping List** to send the ingredients to a list. A recipe marked public still requires the visitor to pass the Umbrel login screen.

## Optional password reset emails

Save your password in a password manager. Reset emails are off until you supply these values in Umbrel app settings.

| Setting | Value |
| --- | --- |
| `PUBLIC_URL` | Full HTTPS address that opens Tamari on your network, such as `https://umbrel.local:28425` |
| `MAIL_SERVER` | Hostname of an SMTP server supporting STARTTLS |
| `MAIL_PORT` | Submission port, normally `587` |
| `MAIL_USERNAME` | Sender email address used to sign in to SMTP |
| `MAIL_PASSWORD` | Dedicated app password for this sender |

The person opening the reset link must be able to reach that address and pass Umbrel login. Use a dedicated SMTP account. People with access to Umbrel app settings can see the credentials. Tamari may also send application errors to the configured mailbox.

## Storage and recovery

Stop Tamari and back up the entire `data/tamari` directory before an update. It contains the SQLite database, recipe photos, migration history and generated keys. Keep the backup private. Restore all files together with their original ownership while the app is stopped. Start the same version, sign in and check a recipe, its photo and a planned meal. An account export is useful for moving recipes, but it does not include every account or the server keys.

## Package details

The [upstream 1.8.1 image](https://hub.docker.com/r/alexbates/tamari/tags?name=1.8.1) is pinned by digest for Linux AMD64 and ARM64. Only the Umbrel proxy joins the default network. Tamari listens on internal port `4888` on a separate network shared with the proxy. The web service runs as UID and GID 1000 with a read-only root filesystem, no Linux capabilities and no privilege escalation. Two Gunicorn workers serve requests after database migration. Temporary files and logs are discarded on restart.

The package gives Tamari its own HTTPS cookie names so other apps on the same host can use their own sessions. It blocks the reserved demo address because upstream resets that account every 30 minutes. The browser formats the two account timestamps locally. Explore, recipe imports and barcode lookups can contact external services. The optional REST API is off.

[Upstream source and release notes](https://github.com/alexbates/Tamari/releases/tag/v1.8.1) · [Documentation](https://tamariapp.com/docs/) · [Community Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Tamari is developed by Alex Bates. The [bottle artwork](https://github.com/alexbates/Tamari/blob/v1.8.1/app/static/logo-light.png) appears on a mint background for this store. The gallery shows a local sample cookbook with [Tamari's example photos](https://github.com/alexbates/Tamari/tree/v1.8.1/rpdocker). See the [GNU General Public License v3](LICENSE).

# Docs on Umbrel

A collaborative editor for documents and team knowledge

[Docs](https://github.com/suitenumerique/docs) is La Suite numérique’s collaborative document editor. This package runs the editor, Keycloak, PostgreSQL, Valkey and versioned S3-compatible storage on your Umbrel.

## First sign-in

1. Install **Docs** from Denny’s Community App Store. The first start initializes the databases and can take a few minutes.
2. Trust your Umbrel’s local HTTPS certificate on the devices you use with Docs. Open the app from the dashboard, choose **Start Writing** or **Sign in**, and enter `admin` and the app password shown by Umbrel.
3. To add someone, open `/auth/admin/docs/console/` on the same HTTPS address and sign in as `admin`. Choose **Users → Add user**, enter a username, first name, last name and email, and set a password under **Credentials**. Mark the email verified after confirming it belongs to that person. People sign in once before they appear in the editor’s sharing dialog.

Document links use the local HTTPS address and work for devices that can reach it. To send invitation emails, enter your SMTP details under the app’s advanced settings. You can already share a document with another local user through the editor. If you rename the Umbrel host after installation, update the Docs client’s redirect URI, web origin and post-logout redirect in the Keycloak realm to the new address.

## Optional writing assistant

In the app’s advanced settings, enter your OpenAI-compatible provider’s base URL, API key and model, then enable AI writing tools. The provider can run on your own network. When a user invokes the assistant, Docs sends the text needed for that action to the configured endpoint.

## Backup

Stop Docs and back up the entire app data directory together with your Umbrel configuration and recovery information. PostgreSQL holds accounts, permissions and document content. Valkey holds edits awaiting persistence, RustFS keeps attachments, and the two key directories hold the services’ signing identities. Restore them together before starting the app.

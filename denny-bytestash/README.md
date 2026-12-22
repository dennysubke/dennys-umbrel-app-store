# ByteStash on Umbrel

Keep related code, tests and configuration together. [ByteStash 1.6.3](https://github.com/jordan-dalby/ByteStash/releases/tag/v1.6.3) runs from the upstream Linux image for AMD64 and ARM64. This is an independent community package.

## First use

1. Install the app and open it from Umbrel over HTTPS. Trust your Umbrel certificate on the device if prompted.
2. Sign in as `admin` with the app password in Umbrel’s **Default credentials**. The first launch creates this account before accepting connections.
3. Choose **New snippet**. Give each file a name and language, add categories, then save. Enable **Include Code in Search** in Settings to find text inside a file.

You can change your password in the user menu. Umbrel continues to display the original password. A restart preserves your new password and any changes to administrator roles. A restored database keeps its existing accounts.

## Access and integrations

Keep **Require Umbrel login** enabled. This covers the web interface, registration, administration, key management, public gallery and shared links. A recipient needs access to Umbrel even if you leave ByteStash’s own login requirement off for a link. You can set an expiry and revoke the link later.

New registrations are off. To add another user, temporarily set `ALLOW_NEW_ACCOUNTS` to `true` in the Umbrel app settings, then close registration again. New users have no admin rights. `TOKEN_EXPIRY` controls new login sessions and defaults to 24 hours.

For native clients, open the user menu and choose **API Keys**. Copy the key when it appears. Only the following routes accept direct client access without the Umbrel login screen. ByteStash still requires authentication.

| Client | Route on the app’s HTTPS origin | Credentials |
| --- | --- | --- |
| Snippets REST API | `/api/snippets` and its subpaths | `x-api-key` header or ByteStash session |
| MCP over Streamable HTTP | `/mcp` | Bearer token or `x-api-key` header |

Use the same hostname and port as the app, normally `https://umbrel.local:28396`. The client must be able to reach Umbrel and trust its certificate. Generate a separate key per client. Keys permit reading, editing and deleting your snippets. Revoke unused keys and avoid sending private code to external services.

## Storage and recovery

The web service runs as UID and GID 1000 on a separate Docker network. Only Umbrel’s proxy connects it to the shared network. The image filesystem is read-only and the app publishes no host ports.

The bind mount `data/snippets` maps to `/data/snippets`. It includes the SQLite database, related journal files, startup backup and the randomly generated `.jwt_secret`. Stop ByteStash and back up the entire directory, including hidden files. Protect backups like credentials. For recovery, restore the directory with its original ownership while the app is stopped, then start the app. A snippets export alone omits accounts and settings.

## Sources and license

[Upstream source at the packaged revision](https://github.com/jordan-dalby/ByteStash/tree/a6b8d604efee830de9d804f3ee06452eb33025f6) by Jordan Dalby and contributors. See the included [GNU GPL v3](LICENSE). The [upstream app mark](https://github.com/jordan-dalby/ByteStash/blob/v1.6.3/client/public/logo512.png) is sized for a 256 px square with a solid background. Gallery screenshots show the packaged version with sample code.

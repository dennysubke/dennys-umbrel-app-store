# Apprise on Umbrel

Apprise sends a single message to one or more services. The [Apprise API 2.4.0 container](https://github.com/caronc/apprise-api/tree/v2.4.0) includes the [Apprise 2.4.0 library](https://github.com/caronc/apprise/tree/v2.4.0), a web editor, a REST API and a reminder scheduler.

## First notification

1. Open Apprise from Umbrel over HTTPS. On a default installation the address is [https://umbrel.local:18947](https://umbrel.local:18947). Trust your Umbrel local certificate authority on the device you use.
2. Enter `admin` and the app password shown in Umbrel. Leave **Config ID** empty.
3. Choose **New Configuration** and give it an ID such as `backups`. Under **Configuration**, add a [service URL](https://appriseit.com/services/) for a destination you control. For a self-hosted ntfy server, replace the example hostname and topic below with your own. Put the URL immediately after the equals sign so the editor can detect the format.

   ```text
   reports=ntfys://ntfy.example.org/my-private-topic
   ```

4. Save the configuration. Open **Review**, select the `reports` tag and send a short test from **Notifications**. Verify that it arrives at the intended destination. To send a message on a schedule, use **Reminders** and choose the correct time zone.

## Connect a backup job

Open **Authentication** for the `backups` configuration. Choose **Locked**, set the username to `backup-job` and give it its own strong password. A locked client must specify a tag and cannot read the stored notification URLs. Use separate configurations when jobs need different recipients. Tags select recipients within a configuration.

Once the machine running the job trusts Umbrel's certificate, test the connection with curl. It will prompt for the configuration password.

```sh
curl --fail-with-body --user backup-job \
  --header 'Content-Type: application/json' \
  --data '{"title":"Nightly backup","body":"All files copied.","tag":"reports"}' \
  https://umbrel.local:18947/notify/backups
```

Use the hostname shown by Umbrel if it differs. A client with a private CA bundle can pass `--cacert /path/to/umbrel-ca.crt`. Keep passwords out of command history. For unattended jobs, use the client's secret store.

## Access and storage

- Apprise handles browser sign-in and HTTP Basic authentication so API clients can connect without an Umbrel dashboard session. Anyone who can reach the app can reach the login screen. Keep it on a trusted network. **Public** access allows anyone who knows the ID and a tag to send messages.
- An optional `APPRISE_TRUSTED_ORIGINS` setting replaces the automatic local HTTPS origin. If you use a reverse proxy, list every browser origin with its scheme and port, for example `https://umbrel.local:18947,https://alerts.example.org`. Keep the original Host and Authorization headers. Remote attachment downloads from private addresses are blocked.
- Back up `data/config` and `data/attach` together. They hold service URLs, credentials, reminders, state and uploads. Protect the backup like a password vault. Scheduled messages require the app to be running.
- The server runs as UID and GID 1000 with a read-only root filesystem. Only the app proxy joins Umbrel's shared network. The internal port 8000 is not published.

See the [API reference](https://appriseit.com/api/endpoints/) and [upstream authentication guide](https://github.com/caronc/apprise-api/blob/v2.4.0/README.md#authentication).

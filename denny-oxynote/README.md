# Oxynote on Umbrel

A team wiki with live metrics and logs alongside runbooks

Open Oxynote from your Umbrel dashboard. Sign in as **admin@example.com** with the password under **Oxynote → App settings → Default credentials**. Change the email address in your profile. You can also choose a new password there. A restart preserves your changes.

## Invite your team

Create a page from the workspace sidebar. Use the slash menu to insert a chart or logs. Configure your own data sources in the workspace settings. The editor, comments and reviews work with the local database.

Copy invitation links in workspace settings and share them with your teammates. If they use a custom domain, set `OXYNOTE_PUBLIC_URL` to that HTTPS origin in Umbrel and forward WebSocket connections as well as HTTP requests. Open the configured origin for sign-in and editing. To enable invitation and password reset emails, set both SMTP settings. With no relay, save your password somewhere you can retrieve it.

## Back up the workspace

PostgreSQL, uploaded files, the search index and generated encryption keys are kept together in `data/instance`. To back up the running app with Oxynote’s own command, run this on the Umbrel host.

```sh
sudo docker exec denny-oxynote_web_1 backup > oxynote-backup.tar
```

The archive contains your instance keys. Keep it private. For a filesystem backup, stop the app before copying the complete data directory.

[Oxynote self-hosting and restore instructions](https://github.com/oxynote/oxynote/blob/v0.12.2/docker/prod/README.md) · [Optional AI configuration](https://github.com/oxynote/oxynote/blob/v0.12.2/docs/ai.md)

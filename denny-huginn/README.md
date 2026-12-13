# Huginn on Umbrel

A toolkit for monitoring websites and automating online tasks

## Try a price alert

1. Install Huginn from [Denny’s Community Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust the Umbrel HTTPS certificate and open Huginn from the dashboard. The usual address is `https://umbrel.local:8988/agents`. The initial download and database migration can take several minutes.
2. Use `admin` and the password under **Default credentials** in Umbrel. Open **Account → Account** to change the placeholder email and the password. Umbrel keeps displaying the initial password after a change.
3. In **Agents**, open **Sample price** and click **Submit**. Look in **Events** for the coffee grinder priced at 39. The worker runs **Under 50** and adds a second event with the sale message. Refresh after a few seconds if only the input is visible.
4. Change the sample price to 55 and submit again. Only the input appears this time. Open **Agents → View diagram** to see how the two agents connect.

The example needs no external services and only runs on submission. Both agents keep events for seven days. You can delete the example and its agents. To watch a real page, use **New Agent** to create a Website Agent, test the extraction and connect the resulting events to your own rule.

## Connections and mail

Huginn handles authentication. Umbrel terminates HTTPS on the LAN. Keep the instance on a trusted network. Create additional accounts for trusted people through **Account → User Management**. The public example invitation code is replaced by a secret specific to your installation.

- **Webhooks** work without an Umbrel browser session. Create a Webhook Agent and copy its generated HTTPS URL. Anyone with the URL can trigger the agent. Treat URLs and logs as sensitive. The sender needs to reach the Umbrel hostname and trust its certificate.
- **Outbound requests** use the bundled Smokescreen proxy for Huginn HTTP clients by default. It blocks private destinations. If you need access to local HTTP services, you can turn off `ENABLE_SMOKESCREEN` in the app settings. This applies to every user and agent. Other protocols such as MQTT and IMAP connect directly. Review [Huginn’s network guidance](https://github.com/huginn/huginn/blob/v2026.11.30/doc/manual/outbound-requests.md) before importing scenarios.
- **Email** requires your own SMTP relay. Set the server, port, login, password and authorized sender in the advanced app settings. Use port 587 with `SMTP_SSL` set to false for STARTTLS, or 465 and true for implicit TLS, according to your provider. Save a working email address in your account for password resets. The example uses the event list and sends no email.

## Storage and updates

MySQL stores users, credentials, agents, events and jobs in `data/mysql`. Set retention on busy agents to limit disk use. For a manual backup, stop Huginn in Umbrel and copy the app data directory with ownership and permissions intact. Protect the backup and record custom settings securely. Restore while stopped with the same Umbrel secrets and compatible MySQL version. Back up before removing or upgrading the app. A scenario export alone omits accounts, saved credentials and event history.

This package pins the official [Huginn single-process image](https://github.com/huginn/huginn/pkgs/container/huginn-single-process) and [MySQL 8.4 LTS](https://hub.docker.com/_/mysql) by multi-platform digest for AMD64 and ARM64. A setup container applies migrations and initializes the database once. Only setup receives the initial login password. The web server and background worker run without root privileges, use the bundled Ruby dependencies and share a dedicated database account. MySQL stays on an internal network. The package publishes no additional host ports.

[Huginn v2026.11.30](https://github.com/huginn/huginn/releases/tag/v2026.11.30) · [Documentation](https://github.com/huginn/huginn/wiki) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The [gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-huginn) uses the [upstream app icon](https://github.com/huginn/huginn/tree/v2026.11.30/media/iOS) and [example screenshots](https://github.com/huginn/huginn/tree/v2026.11.30/doc/imgs) from the [MIT-licensed Huginn project](https://github.com/huginn/huginn/blob/v2026.11.30/LICENSE). The screenshots show example workflows.

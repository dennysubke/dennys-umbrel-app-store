# kwant on Umbrel

A team of AI bots for shared chats and scheduled tasks

## First sign-in

1. Trust your Umbrel HTTPS certificate on this device. Keep **Require Umbrel login** enabled. Right-click **kwant** on the Umbrel home screen and choose **Show default credentials**.
2. Open [kwant](https://umbrel.local:18799/) from Umbrel. If you renamed your device, use its actual hostname. Paste the **app password** into **Link or token** and choose **Continue**. Leave your Umbrel owner password and AI keys out of this box.
3. Connect your AI account. Choose **Paste an API key** to use an existing provider, or configure a compatible model server in the account settings. The default space starts with Assistant, Researcher and Writer. Models and API credits are separate.
4. Ask Researcher to compare two options, then mention **@Writer** in the same chat to draft a summary. For recurring work, ask for a schedule and check the time zone, next run and destination in **Routines**. Open **Mission board** to review results.

## Access and storage

- The app password gives full access to this kwant instance. Share it only with people you trust. Browsers can stay signed in for a year. Review **Settings → Signed-in devices** to revoke access.
- Keep approvals enabled and inspect what a bot will send or change. A connected provider receives the content sent to it. Scheduled runs can use paid credits while you are away.
- Stop kwant before a manual backup. Copy the entire `data` folder, including `kwnt.db`, the vault and its key, workspaces and the home directory. Protect the backup like a password. Restore the entire folder together.
- The [official image](https://github.com/alexsergivan/kwant/pkgs/container/kwnt) runs as UID and GID 1000 on AMD64 and ARM64. Umbrel handles HTTPS and updates. Only the app data folder is mounted. The container has a read-only root filesystem and its own Docker network. The startup sign-in link and QR code are kept out of the logs.

## What this package includes

Like the [developer's Umbrel package](https://github.com/alexsergivan/kwant/tree/main/deploy/umbrel/kwant), this runs the standalone server with its embedded web UI. The optional AI command-line tools, Laya router and separate Chromium service are absent. Use an API key or a compatible server for bots. Mention a bot directly to choose who answers. Otherwise kwant can use its built-in keyword matching.

There is no host Docker socket or mount of your Umbrel files. Features that require per-team Docker containers, such as the built-in shell tool, and the optional VM browser are unavailable. External clients, webhooks and integrations that cannot sign in to Umbrel first cannot reach the protected routes.

[Project](https://kwant.si/) · [Release](https://github.com/alexsergivan/kwant/releases/tag/mac-v0.12.38) · [Request by @alexsergivan](https://github.com/dennysubke/dennys-umbrel-app-store/issues/477) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits and license](NOTICE)

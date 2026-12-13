# Gogs on Umbrel

A lightweight Git server for code, issues and pull requests

## First sign-in

1. Install Gogs from [Denny’s Umbrel App Store](https://github.com/dennysubke/dennys-umbrel-app-store). Trust the Umbrel LAN certificate on each device that will use HTTPS.
2. Launch Gogs from your dashboard, typically at `https://umbrel.local:8968`. Use the LAN hostname shown by Umbrel. This is the name on the certificate and in the clone URLs.
3. Sign in as **umbrel** with the generated password in Umbrel’s app settings. Change it in your Gogs settings and replace `umbrel@example.invalid` with your own email address. Umbrel continues to display the original password after you change it.
4. Choose **New Repository**, name the project and initialize it with a README. The default branch is `main`.

Gogs handles authentication for the browser, API and Git clients. The login page is reachable without an Umbrel session. The installation wizard and open registration are disabled. Repositories require sign-in. Use the admin panel to add collaborators, then grant access to specific repositories or teams. Keep both ports on your trusted LAN. Outgoing mail is disabled by default.

## Connect a Git client

Copy the HTTPS or SSH address from the repository page. For example, for a repository named `notebook` on a device named `umbrel.local`, choose one of the following commands.

```sh
git clone https://umbrel.local:8968/umbrel/notebook.git
git clone ssh://git@umbrel.local:12268/umbrel/notebook.git
```

For HTTPS, make sure Git also trusts the Umbrel LAN certificate. Enter your Gogs username and use a personal access token at the password prompt. Avoid including secrets in a remote URL. For SSH, add your **public** key to your Gogs account first. The SSH endpoint accepts Git commands only. It does not open a shell on your Umbrel.

## Back up and restore

Stop Gogs before copying the entire `data/gogs` directory. Keep its ownership (UID and GID 1000) and permissions intact. Store the copy privately, as it includes credentials, keys and private projects.

| Path inside the backup | Contents |
| --- | --- |
| `git/gogs-repositories` | Git repositories and wikis |
| `gogs/conf/app.ini` | Installed configuration and secret key |
| `gogs/data/gogs.db` | SQLite database with users, issues, access rights and repository metadata |
| `gogs/data/ssh` | SSH server identity |
| `gogs/data` | Attachments, avatars and Git LFS objects |

Restore the complete directory while the app is stopped. Start Gogs and check that you can sign in and clone a private repository. Setup preserves existing accounts and refuses to replace an incomplete configuration or database.

## Package details

The [upstream non-root image](https://github.com/gogs/gogs/blob/v0.14.4/docker-next/README.md) is pinned by digest for AMD64 and ARM64. A one-time setup process runs with only loopback access. The running Git service has a read-only root filesystem and receives no initial password. Umbrel terminates HTTPS on TCP 8968 and forwards requests to internal port 3000. Gogs listens for Git over SSH on internal port 2222, published as TCP 12268.

[Source](https://github.com/gogs/gogs) · [Release notes](https://github.com/gogs/gogs/releases/tag/v0.14.4) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

# Orca on Umbrel

Run [Orca Web](https://orca.dev) and its [Remote Orca Server](https://orca.dev/docs/remote-servers) on your own Umbrel. Open a Git repository, start coding agents in separate worktrees, review changes and use a terminal from a desktop browser. Orca calls the remote server a beta feature. This package is maintained independently by the community.

## First session

1. Allow a few minutes for installation. Reserve 5 GB of free space plus room for your projects. The installer needs HTTPS access to GitHub Releases and npm. It downloads the pinned tools once and reuses them at startup.
2. Open Orca from Umbrel over HTTPS. Trust your Umbrel LAN certificate, sign in to Umbrel and enter the **app password** from Orca’s default credentials. Use only a browser you trust with access to a shell. The address on a default installation is `https://umbrel.local:13035`.
3. Add a project under `/workspace`. Clone a Git URL or open an existing folder. Use a project with an initial commit before you create additional worktrees.
4. Open a terminal in Orca. Run `codex login --device-auth` to sign in with ChatGPT or `claude auth login` for Claude Code. Follow the provider instructions in a browser. Use only a code from a session you started. For GitHub CLI run `gh auth login --web` separately. You can use Git, the editor and terminal without a model account.
5. Start with approval prompts enabled. Review changes and tests before pushing. An active session may keep working when you close the browser. Stop running tasks before restarting or updating the app.

## Files and accounts

| Container path | Use |
| --- | --- |
| `/workspace` | Persistent projects in `data/projects` |
| `/home/node` | Persistent home in `data/home`, including Orca settings, worktrees, Git configuration, provider sessions and pairing keys |
| `/projects` | Optional writable folder chosen in the Umbrel app settings |
| `/tools` | Verified tools in `data/tools`, read-only in the IDE and excluded from backups |

Back up the home and projects together. Protect your backups like passwords. Back up any external folder separately. Removing the app can remove its data. Set the time zone in Umbrel if you schedule tasks.

## Access

- Keep Umbrel authentication enabled. Use a private LAN or VPN. Only the Umbrel app proxy serves the interface. The server listens on loopback inside the container. This integration is for browsers. Native desktop and mobile clients cannot complete the Umbrel login. Desktop control, Docker builds and a graphical desktop are not provided.
- To pair again, visit `/_orca` on the same HTTPS origin. Run `orca-ide pair devices` in the app terminal to list clients and `orca-ide pair revoke DEVICE_ID` to revoke one. Removing a local browser profile alone does not revoke a remote device.
- Anyone with paired access can run commands, modify mounted files, use saved accounts and reach network services. Only open trusted repositories. Grant access to a dedicated folder only if needed. No Docker socket or Umbrel home is mounted.
- Model requests can send code and terminal output to your provider. Its fees and limits apply. Orca telemetry is disabled. Orca Cloud features and integrations can require separate accounts.

## Installation details

The installer verifies SHA-256 for the official [Orca 1.4.314](https://github.com/stablyai/orca/releases/tag/v1.4.314) Linux server, its matching Linux desktop package and GitHub CLI 2.108.0. It extracts the browser renderer from the Debian archive without running package scripts. Orca serves its own web manifest. Codex CLI 0.178.0 and Claude Code 2.1.352 are checked against npm SHA-512 digests. The Debian-based Node image supplies Git. The installer has no access to the project or profile. If setup stalls, check disk space, DNS and the installer log in Umbrel.

Orca is distributed under the [MIT license](LICENSE). The icon and example views come from the upstream project. The installed browser interface can differ from the examples. [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

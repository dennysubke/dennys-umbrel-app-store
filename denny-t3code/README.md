# Code Harbor on Umbrel

Code Harbor is an **unofficial installer for [T3 Code](https://github.com/pingdotgg/t3code)**. It is not affiliated with, maintained by or endorsed by T3 Tools, Inc. It retrieves the original, unmodified Linux release on your own machine. The package and artwork are independent.

## First sign-in

1. Allow a few minutes for installation. The setup container downloads about 520 MB from GitHub Releases and npm in addition to the base image. Allow 4 GB of free space plus room for your projects.
2. Open Code Harbor from Umbrel over HTTPS. Trust your Umbrel LAN certificate on this device. Keep Umbrel authentication enabled. On **Pair this browser**, enter the **app password** from Umbrel’s Default credentials. Each browser needs to be paired once. Use only a browser you trust with access to the terminal.
3. Choose **Set up** next to **Codex** on the welcome screen. On another device, such as a phone visiting `https://umbrel.local:3773`, follow the OpenAI link and enter the device code there. If required, enable device code sign-in for Codex under ChatGPT → Settings → Security first. Only use a code from a session you just started. Sign in directly with OpenAI. No API key, SSH or Compose edits are needed for a supported ChatGPT account.
4. You can also set up Claude with its own account or choose **Start without an agent** to browse the workspace. Return to **Settings → Providers** at any time. Your provider's usage limits and charges apply.
5. Choose **Add project**. Create a repository in `/workspace`, clone a Git URL or open an existing folder. Start with **Supervised** permissions. Review changes and tests before pushing. For GitHub operations, connect only the repositories you need in **Settings → Source control & issues**. Provider login and GitHub authorization are separate.

## Where the files live

| Container path | Contents |
| --- | --- |
| `/workspace` | Persistent projects under `data/projects` |
| `/home/node` | Private home under `data/home`, including T3 history, worktrees, provider sessions and Git configuration |
| `/projects` | Optional writable folder chosen in the Umbrel app settings |
| `/tools` | Verified tools, read-only for the workspace and excluded from backups |

Back up projects and the private home together. Backups can contain credentials. Back up any external folder separately. Changing that folder changes what the terminal and agents can edit. Uninstalling the app may remove local work. To use scheduled tasks, set **TZ** to your time zone, for example `Europe/Berlin`. Tasks that require your approval will wait for you.

## Access and boundaries

- Umbrel protects the HTTPS interface and WebSocket on port 3773. A short-lived, single-use token pairs the current browser. No pairing secrets are printed to the container logs. To pair again, open the app root in a fresh browser session. Remove lost devices in the T3 access settings.
- For mobile access, use your phone's browser on a trusted network. Native clients cannot automatically pass Umbrel's login. This package configures no public tunnel, port forwarding or separate direct access. Do not expose the workspace publicly.
- The terminal and agents share one unprivileged user inside the web container. Anyone with access can modify projects, run commands, use stored accounts and reach network services. No Docker socket, whole Umbrel home or other apps' data is mounted. Use a separate machine or CI for Docker builds.
- The model runs with your provider. Prompts, selected code and command output can be sent there. T3 product telemetry is disabled. Install only software and open only repositories you trust.

## Maintenance

The installer checks the architecture and verifies SHA-256 or npm SHA-512 before extracting the official archives for [T3 Code 0.1.16](https://github.com/pingdotgg/t3code/releases/tag/v0.1.16), Codex CLI 0.178.0, Claude Code 2.1.352 and GitHub CLI 2.108.0. Git and Node.js are included in the pinned Debian image. Updates to the pinned tools come through the community store. The installer exits after success and subsequent starts reuse the cache. If the setup page keeps refreshing, check the install container logs, DNS, disk space and HTTPS connectivity to GitHub and npm.

[Codex login](https://t3.codes/docs/providers-codex) · [User guide](https://t3.codes/docs) · [Brand policy](https://github.com/pingdotgg/t3code/blob/main/TRADEMARK.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

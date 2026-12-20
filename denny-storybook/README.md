# Storybook on Umbrel

Use [Storybook](https://github.com/storybookjs/storybook/releases/tag/v11.0.7) to review components and share individual states over your local network. This community package serves a production Storybook. Source editing, hot reload and builds for your own projects stay on your development computer.

## First launch

1. Install **Storybook** from Denny’s Umbrel App Store on umbrelOS 2.x. Keep **Require Umbrel login** enabled. Allow a few minutes for the initial download from npm and the example build.
2. Trust your Umbrel’s local certificate and open the app from the dashboard. The usual address is [https://umbrel.local:6006](https://umbrel.local:6006). Your Umbrel account provides access.
3. In **Explore → Trail collection**, edit the heading in **Controls** or filter the cards. Select **Components → Trail card → Docs** to compare variants. In **Packing list → Pack Last Item**, open **Interactions** to replay the test, then **Accessibility** to inspect the scan.
4. Copy the address of a story to share that state with another authorized viewer. Controls and selections are for previewing changes. They do not update your source code.

## Publish a project

1. On your computer, use the [production build command](https://storybook.js.org/docs/sharing/publish-storybook) for your project, usually `npm run build-storybook`. To start with these examples, copy the [workshop](workshop) directory, use Node.js 24 and run `npm ci`, `npm run dev` for local editing and `npm run build` for export.
2. Copy the entire `storybook-static` output folder to Umbrel Files. Include the assets and all subdirectories. Keep the original project and backups separately.
3. Open Storybook’s app settings on Umbrel and connect **Storybook build** to the directory that directly contains `index.html`, `iframe.html` and `index.json`. Save and reopen the app. A published project carries its own version, framework and addons.
4. For updates, upload a complete new folder and switch the selection. To restore the examples, disconnect the folder. The app reads your build without changing it. If you still see the examples, check the selected folder and the three entry files, then reload from the dashboard.

**Only share trusted builds.** Files in the selected directory can be requested by viewers, and JavaScript from that directory runs in their browsers. Select a dedicated export folder without secrets or private documents. Third-party components may contact remote services. The app does not run npm commands on files from Umbrel Files.

## Runtime and updates

Both images are pinned by digest for Linux AMD64 and ARM64. The short-lived Node.js service runs `npm ci --ignore-scripts` against the bundled lockfile, builds the examples with Storybook telemetry disabled and removes the working directory. It has no access to the selected folder. On restart it reuses the completed site when the example sources and build script match. A changed or missing cache needs internet access to rebuild.

Only the Umbrel proxy accepts inbound traffic. Nginx runs without root privileges on a separate internal network, with read-only mounts and no directory listing. The generated examples under `data/cache` are excluded from backups. Back up your own export and sources separately.

[Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-storybook) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

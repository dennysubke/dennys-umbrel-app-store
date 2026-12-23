# Imagor Studio on Umbrel

[Imagor Studio](https://github.com/cshum/imagor-studio) lets you organize photos in folders and edit them in a browser. Use layers to combine images or add text. Save a layout as a template to use it with other pictures.

## First launch

1. Keep **Require Umbrel login** enabled. Open Imagor Studio from the Umbrel dashboard. The usual address is [https://umbrel.local:28415](https://umbrel.local:28415). Use the hostname shown by your Umbrel and trust its local certificate.
2. Enter a username and a unique password twice, then select **Create Account**. This creates the first administrator. No default credentials or email service are needed. The **Unregistered** badge refers to an optional license for features such as custom branding.
3. Drag an image into **Home**. Open its menu and choose **Edit**. Try changing the aspect ratio or adding a text layer. Use **Output & Compression** to choose a format and quality, then open the menu next to **Copy URL** to download a copy.
4. To reuse an edit, press **Ctrl+S** or **Command+S** in the editor. Choose a name and a writable location under **Home**, then select **Save Template**. A template stores editing instructions and refers to its source images. Moving or deleting those files can break the preview.

## Work with photos you already have

In the Umbrel app settings, select a folder under **Existing photos** and save. Open **Umbrel-Photos** in the gallery to browse the selected folder in place. Choose only files you want gallery users to see.

The selected folder is read-only. You can preview edits and download results. Save templates outside it. Upload, rename, move and delete actions are available in the app's own gallery and affect real files. Reserve the name **Umbrel-Photos** in Home. A folder with that name is hidden while the mount is active and reappears when you clear the selection.

## Storage and recovery

| Location in the app data directory | Contents |
| --- | --- |
| `data/database` | SQLite database, accounts and settings |
| `data/gallery` | Uploads, folders, templates and previews |

For a manual backup, stop Imagor Studio and copy both directories together. Back up the selected Umbrel Files folder separately. Keep the Umbrel recovery information safe. The two signing secrets come from Umbrel and must remain stable for existing sessions and signed URLs. Restore the directories with ownership preserved for UID and GID 1000, reconnect the same folder and check a known template.

## Package details

The [upstream image](https://hub.docker.com/r/shumc/imagor-studio/tags?name=1.2.5) is pinned to the Linux AMD64 and ARM64 image index. Umbrel supplies HTTPS and protects the setup page, API and copied image links. Recipients need access through Umbrel. To share a result without granting that access, download a copy.

This package uses local storage. The server runs as UID 1000 on an internal Docker network with no published ports or outbound internet connection. External S3 storage is outside this configuration. Only the app proxy joins Umbrel's shared network. The package starts the original binary directly because the upstream startup script manages system accounts and changes file ownership. The container has a read-only root filesystem, a temporary working directory and no Linux capabilities.

The decoded image cache defaults to 128 MiB. In the app settings, select 67108864 for 64 MiB or 268435456 for 256 MiB. Processing large images can require additional memory beyond this cache.

## Credits and support

[Imagor Studio 1.2.5](https://github.com/cshum/imagor-studio/tree/v1.2.5) by cshum is released under the [GNU AGPL v3](https://github.com/cshum/imagor-studio/blob/v1.2.5/LICENSE). The store uses the [upstream icon](https://github.com/cshum/imagor-studio/blob/v1.2.5/web/public/icon.png) on white and the [gallery and layer editor screenshots](https://github.com/cshum/imagor-studio/tree/v1.2.5/docs/static/img) from the project. The export screenshot shows [Webb Reveals the Carina Nebula](https://science.nasa.gov/image-detail/web-first-images-release/) by NASA, ESA, CSA and STScI.

[Documentation](https://docs.studio.imagor.net/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/cshum/imagor-studio/issues)

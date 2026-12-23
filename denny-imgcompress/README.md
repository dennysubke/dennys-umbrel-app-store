# ImgCompress on Umbrel

[ImgCompress](https://imgcompress.karimzouine.com) converts, compresses and edits images on your Umbrel. The official image includes the models for background removal and upscaling. You can start without an API key, an account with a third party or a GPU.

## First conversion

1. Open ImgCompress from the Umbrel dashboard. The default local address is https://umbrel.local:28421. Trust your Umbrel HTTPS certificate on the device you use to upload pictures. Keep **Require Umbrel login** on because ImgCompress has no separate user accounts.
2. Select **WebP** under **Output Format**. Choose **Set by File Size** and enter a target size in MB, or use **Set by Quality**. Add the originals to the drop area.
3. Choose **Edit image** beside a file to crop it, set an exact size, change the background or add text. Save your changes and select **Start Converting**.
4. Download individual results or choose **Download All as Zip** for a batch. For a transparent cutout, use PNG or WebP and enable **Remove background with AI**.

Use **What can I open?** to see which input types the app has tested. A batch exported as PDF can produce separate files. Try one photo before upscaling an entire folder. Large exports can occupy the CPU, memory and disk for a while.

## App settings

| Setting | Default | When to change it |
| --- | --- | --- |
| `MAX_UPLOAD_SIZE_MB` | 1024 | The backend applies this MiB limit to the whole upload request, including form data. Split a large batch or increase the limit if needed. |
| `WEB_WORKERS` | 1 | Additional workers may help several users at once. Each worker can load its own copy of an AI model. |
| `DISABLE_LOGO` | false | Set to true to hide the mascot. |

Finish active conversions before changing settings or restarting. After an upload completes, processing continues if you close the tab. Return using the same browser profile and address. The browser stores a private key for the most recent job. Clearing site data or starting a new job can make earlier results inaccessible.

## Storage and privacy

ImgCompress uses the private `data/jobs` directory for temporary uploads, converted files, job state, caches and rotating logs. The app removes source copies after processing and checks for inactive results hourly and during use. Completed results survive an app restart until cleanup after 48 hours of inactivity. A restart can interrupt an unfinished conversion.

Download anything you need to keep. Temporary files under `data/jobs` are excluded from Umbrel backups. Keep your original files separately. The shared storage manager, its log viewer and the browser's GitHub update check are disabled. The server runs on an internal network without a published port. Umbrel handles browser access and authentication.

## Packaging and credits

The package pins the [upstream Docker image](https://hub.docker.com/r/karimz1/imgcompress/tags?name=1.0.0) by its AMD64 and ARM64 index digest. The bundled background removal model is readable only by UID 65532. An offline setup container adjusts ownership and permissions on the job directory itself, then exits. The web service runs as UID 65532 with a read-only root filesystem and a small writable runtime configuration directory.

ImgCompress and the [captain artwork](https://github.com/karimz1/imgcompress/blob/release_1.0.0/frontend/public/logo-face.webp) are by Karim Zouine. The store icon places the original artwork on a blue background. The gallery shows the running app with generated sample imagery. See the [upstream source](https://github.com/karimz1/imgcompress/tree/release_1.0.0), [license](LICENSE) and [release notes](https://github.com/karimz1/imgcompress/releases/tag/release_1.0.0).

[Umbrel package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [ImgCompress issues](https://github.com/karimz1/imgcompress/issues)

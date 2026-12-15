# SnapOtter on Umbrel

A toolkit for images, video, audio and PDFs

## First sign-in

1. Open SnapOtter from Umbrel. Use the hostname on your Umbrel HTTPS certificate, usually `https://umbrel.local:1349`.
2. Log in as `admin` with the password under **Default credentials** in Umbrel. Choose a new password when prompted. Umbrel continues to display the original password.
3. Pick **Compress Image**, upload a picture and set **Target Size** below the original file size. Compare the preview and file size before downloading. A fixed quality level can make an already compressed photo larger. Save results in **Files** if you need them later. Temporary job results expire after 72 hours by default.

Use **Automate** to combine tools. For example, resize a folder of photos, strip metadata and convert them to WebP. Save the pipeline to reuse the same steps on the next folder.

## Access and privacy

SnapOtter handles login for the web interface and authentication for API clients. Use a separate [API key](https://docs.snapotter.com/api/rest) per integration. Keep the service on a trusted network and treat result links as private. Anyone with a temporary download URL may be able to retrieve its result until it expires. Administrators can access other users’ libraries.

The package disables product analytics and crash reporting. Local tools process files on Umbrel. Importing URLs and installing optional AI bundles contact external servers. No other Umbrel app or external account is required.

## Hardware and limits

The same pinned release runs on AMD64 and ARM64. The main download is about 3.9 GB on AMD64 and 1.8 GB on ARM64. Allow extra space for image extraction, models, jobs and backups. The first launch prepares the processing environment and database.

Start with at least 2 GB of available RAM for basic tools. Video encoding and AI run on the CPU and can take longer on a Raspberry Pi. Optional AI bundles can each use several gigabytes of disk space. Check the [hardware guide](https://docs.snapotter.com/guide/deployment#hardware-requirements) before installing them.

Adjust these values in **Umbrel → SnapOtter → Settings**. Raise them gradually if your machine has enough memory and disk space.

| Setting | Default | Purpose |
| --- | ---: | --- |
| `CONCURRENT_JOBS` | 1 | Parallel batch jobs |
| `MAX_WORKER_THREADS` | 2 | Image processing threads |
| `MAX_UPLOAD_SIZE_MB` | 500 | Maximum size per uploaded file, in MB |
| `MAX_BATCH_SIZE` | 50 | Files per batch |

The workspace limit is 10 GB. Download finished work promptly and keep free space for conversion. An upload limit set to zero removes SnapOtter’s limit. A reverse proxy in front of Umbrel may impose its own limit.

## Storage and recovery

Stop the app before a manual backup and copy all of `data/` with ownership and permissions intact. Restore it while stopped. Include the Umbrel recovery information needed to reproduce the app-specific credentials. Keep backups private.

| Directory | Contents |
| --- | --- |
| `data/app` | Library, logs, local AI runtime and installed models |
| `data/workspace` | Job inputs, intermediate files and temporary results |
| `data/postgres` | Accounts, saved pipelines, settings and library records |
| `data/redis` | Persistent job queue |

PostgreSQL and Redis share a private network with SnapOtter. Only the Umbrel proxy serves web traffic. The database owner runs migrations at startup. Normal queries use a separate restricted role. The app and queue run as UID 1000.

[Source and license](https://github.com/snapotter-hq/SnapOtter/tree/v2.4.0) · [Release notes](https://github.com/snapotter-hq/SnapOtter/releases/tag/v2.4.0) · [Documentation](https://docs.snapotter.com/guide/getting-started)

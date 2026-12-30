# YTPTube

A web interface for downloading videos with yt-dlp

## Upgrade from 1.0.1

1. Let active downloads finish and back up the app before updating. Keep the existing installation. YTPTube migrates its database on the first start.
2. Update YTPTube in Umbrel and open **App settings → Default credentials**. Sign in as `admin` with the app password shown there. The shared password from 1.0.1 no longer applies. If you have already changed your account in YTPTube 2.x, keep using that password.
3. Check your history and retry a failed item. Configuration and completed downloads stay in `data/config` and `data/downloads`. New temporary files go to `data/tmp`. Back up all three before a rollback.

## Update yt-dlp

Restart **YTPTube** in Umbrel to check for the latest stable yt-dlp. The updater runs inside the app. Installing yt-dlp on the Umbrel host has no effect on YTPTube.

On umbrelOS 2.1, open **App settings → Advanced → Environment variables**. Find `YTP_YTDLP_VERSION` under **Suggested by this app** and choose **Apply and restart** after editing it.

- Leave it empty for stable updates.
- Enter `nightly` to test an official pre-release, or enter a specific release number.

## Test the experimental SABR downloader

First retry the video with stable yt-dlp. A SABR warning alone does not identify the cause of a failed download. If the video only offers SABR streams, [yt-dlp PR 13515](https://github.com/yt-dlp/yt-dlp/pull/13515) provides an experimental downloader. [YTPTube supports selecting a GitHub build](https://github.com/arabcoders/ytptube/blob/v2.8.7/FAQ.md#install-specific-yt-dlp-version).

**Only use a build you trust.** This runs third-party code inside the app with access to its data, including saved cookies. A pinned build stops receiving automatic yt-dlp updates until you clear it.

For a temporary test, paste just this value into `YTP_YTDLP_VERSION` and choose **Apply and restart**.

```text
coletdjnz/yt-dlp-dev@886098f1a983c3224469f9a56cfb92d7cb4fab99
```

Retry the video. To restore stable updates, clear the field and choose **Apply and restart** again.

[The 2.8.7 tests](https://github.com/dennysubke/dennys-umbrel-app-store/actions/runs/52694643086) verified that this revision registers the SABR downloader and that switching back works on amd64 and arm64. The download tests use a local video. Results for individual YouTube videos may vary.

If a download still fails, report the YTPTube and yt-dlp versions, the final error line and a public example URL if possible. Remove cookies, tokens, private URLs and personal information.

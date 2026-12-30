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
- For SABR-only streams, see the [experimental yt-dlp downloader](https://github.com/yt-dlp/yt-dlp/pull/13515) and [YTPTube's version instructions](https://github.com/arabcoders/ytptube/blob/v2.8.7/FAQ.md#install-specific-yt-dlp-version). A GitHub build runs code from that repository. Only use sources you trust and prefer a full commit ID to a moving branch.

Clear the field and apply again to return to stable. A SABR warning alone does not identify the cause of a failed download. If a download still fails, report the YTPTube and yt-dlp versions, the final error line and a public example URL if possible. Remove cookies, tokens, private URLs and personal information.

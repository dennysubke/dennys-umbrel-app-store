# LMS on Umbrel

A lightweight music server for browsers and Subsonic players

## Play your first album

1. Put your music in **Files → Home → Music**. To use an existing collection on another drive or share, change **Music** in the Umbrel app settings. LMS sees your choice as `/music` with read-only access.
2. Trust your Umbrel HTTPS certificate and open [LMS](https://umbrel.local:5082/). Substitute your local hostname if you renamed the device. Keep **Require Umbrel login** enabled. The first person to finish setup becomes the LMS administrator.
3. Choose a login and password, click **Create**, refresh the page when prompted and log in. There is no shared default password.
4. Open the user menu at the top right. Under **Libraries → Add**, enter a library name and set **Root directory** to `/music`. Choose **Create**.
5. Open **Scanner → Scan now** from the same menu. When the scan finishes, select **Albums**, open a cover and press **Play**. Set a schedule in **Scan settings** to pick up new files automatically.

LMS reads tags and cover art. Store a `cover.jpg` beside the tracks in an album folder. Use relative paths in M3U or M3U8 playlists. Scanned playlists are shared with other LMS users. A first scan can take time on a Raspberry Pi because LMS analyzes tracks locally for recommendations. If you switch music folders, run another scan.

## Connect a player

Choose **Subsonic API → Generate** from the user menu and copy the **OpenSubsonic API key**. Enter the HTTPS address of LMS, for example `https://umbrel.local:5082`, as the server in your player. Use the key in its API key field. If it only asks for a username and password, use your LMS login and paste the key as the password. The player must trust the Umbrel certificate and resolve its hostname.

Only `/rest/*` skips the Umbrel browser login. LMS checks its own credentials for library access. Keep the key private. Regenerating or deleting it disconnects clients using the old key. Create separate accounts under **Users** for other listeners. Playback goes to your browser or client. The container has no access to the host audio device.

## Storage and privacy

The database, user accounts, API keys, playlists, favorites and cache live in `data/lms`. Stop LMS before a manual backup and save that folder together. Back up your music separately. Restoring the database also restores its credentials. The app uses the official multi-architecture image and runs as an unprivileged user on its own network.

No external account is required. If you enable Last.fm or ListenBrainz, listening activity is shared with the service you configure. Podcast subscriptions contact the selected feed providers and can download episodes to the app data folder.

[Upstream release](https://github.com/epoupon/lms/releases/tag/v3.84.0) · [Player setup](https://github.com/epoupon/lms/blob/v3.84.0/SUBSONIC.md) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Credits](NOTICE)

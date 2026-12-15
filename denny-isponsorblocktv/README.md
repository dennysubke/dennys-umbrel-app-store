# iSponsorBlockTV on Umbrel

[A SponsorBlock client for the YouTube app on your TV](https://github.com/dmunozv04/iSponsorBlockTV)

## Link a screen

1. Open iSponsorBlockTV from Umbrel. Use the HTTPS address from the dashboard, typically `https://umbrel.local:4111`. Keep Umbrel authentication enabled.
2. On the TV, open **YouTube → Settings → Link with TV code**. Use the regular YouTube app with an adult profile. You need the 12 digits shown there, separate from the Google sign-in code.
3. Enter the code, give the screen a name such as **Living room** and select **Link TV**. Leave YouTube open until pairing finishes. Use **Link a TV** to add another screen.
4. Play a video with a known SponsorBlock segment. The listener runs on Umbrel after the dashboard closes. **Listener running** describes the local process. A paired TV may be asleep or offline.

The dashboard uses manual code pairing. No network discovery, host networking, additional Umbrel app or Google password is required. Umbrel and the TV both need internet access.

## Choose what to skip

- **Skip rules** applies to all TVs. Only sponsored segments are selected on first launch. Choose from ten categories and set the threshold in whole seconds. A segment must be longer than the threshold. Set it to zero to skip every marked segment in the selected categories. Deselect every category to disable segment lookups.
- **Playback** controls muting, pressing Skip Ad when it becomes available, autoplay and optional reporting of skipped segment IDs. The first three are on by default. Reporting is off by default. Unskippable ads still play. Some audio outputs, including AirPlay on Apple TV, may prevent muting.
- **TVs → Edit** changes the name and timing for one screen. Start at zero. If skips arrive late, try a positive adjustment such as 250 milliseconds. A negative number delays skips.
- **Channels** keeps the marked parts of videos from specific creators. Add their 24-character channel ID beginning with `UC` and your own [YouTube Data API v3 key](https://developers.google.com/youtube/registering_an_application). The key is used only for channel lookups. The app checks videos against the list at playback time. YouTube ad settings still apply. Removing the last channel clears the saved key.

Use **Save rules** or **Save settings** on the tab you changed. Saving a change restarts the listener briefly for all TVs. You can close the dashboard once the change is confirmed.

## Troubleshooting

If a code expires, reopen the code screen in YouTube and enter the new number. If skipping stops after YouTube resets a screen ID, unlink that TV in the dashboard and link it again. To revoke remote access on the TV itself, remove linked devices in YouTube settings. This can affect other remotes too. Shorts and Kids profiles have [upstream limitations](https://github.com/dmunozv04/iSponsorBlockTV#compatibility). Some videos have no community submissions.

## Data and connections

The Umbrel dashboard wraps the original client in its pinned [v2.11.0 image](https://github.com/dmunozv04/iSponsorBlockTV/releases/tag/v2.11.0) on AMD64 and ARM64. The app runs as a non-root user on a separate Docker network behind the authenticated proxy. No container ports are published directly.

The TV pairing code goes to YouTube once. The client stores screen IDs, device names, preferences and the optional API key in `data/config/config.json`. Treat this file and its backups as private. The dashboard does not return the saved key or screen IDs. Unlinking the last TV stops the listener and preserves your preferences.

During playback the client connects to YouTube and looks up community segments on SponsorBlock using a short hash prefix of the video ID. Enabling skip reports sends segment IDs to SponsorBlock. Channel exceptions send video IDs and the API key to Google and use API quota.

The dashboard is part of this community integration. Client and dashboard are licensed under GPL-3.0. The shield and coin design is adapted from [SponsorBlock](https://github.com/ajayyy/SponsorBlock/blob/master/public/icons/LogoSponsorBlocker256px.png).

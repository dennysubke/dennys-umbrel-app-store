# HandBrake on Umbrel

Convert videos on your Umbrel while your laptop is closed. Open HandBrake over HTTPS from the dashboard. The desktop uses your Umbrel login. All authorized browsers see the same session, so leave **Require Umbrel login** enabled. Keep the desktop on a trusted network.

## Convert a recording

1. Open **Files → Downloads → HandBrake** and copy your video to **Input**. To use an existing library instead, select **Source videos** in HandBrake’s Umbrel settings.
2. In HandBrake, click **Open Source**. Press **Ctrl+L**, enter `/storage` and select the video. Try **General → Fast 1080p30** for a first MP4.
3. Choose `/output` as the destination and give the file a unique name. Click **Start** or use **Add to Queue** to line up several jobs.
4. Find the finished file in **Output**. MP4 files sometimes have an `.m4v` extension. Check the picture, audio and subtitles before deleting an original.

## Convert automatically

Copy a complete clip to **Watch**. After its size has been stable for 15 seconds, the converter uses **General → Very Fast 1080p30** to create an MP4. The original stays in Watch. Existing output files are preserved. Use unique filenames, including across subfolders. For a slow transfer, finish copying outside Watch and then move the file in.

| Default location in Files | In HandBrake | Access |
| --- | --- | --- |
| Downloads/HandBrake/Input | `/storage` | Read-only originals for manual encoding |
| Downloads/HandBrake/Watch | `/watch` | Writable inbox for automatic jobs and temporary locks |
| Downloads/HandBrake/Output | `/output` | Writable destination for finished videos |

Change the three locations independently under **Folder access**. Use separate directories. Keep Output outside Watch to avoid repeatedly converting the results. Only select a folder for Watch if you want its existing contents converted. Set `AUTOMATED_CONVERSION` to `0` to pause automatic jobs, or change `AUTOMATED_CONVERSION_PRESET` for newly added files. Finish active jobs before applying settings, restarting or updating.

Presets, preferences and conversion history live in the app’s persistent `/config` directory. Back up your videos separately, including files on external or network drives. Keep enough free space for both the originals and the new files.

## Platform support

The package selects a pinned image for your CPU. Both variants run the HandBrake desktop, use the same three folders and accept the same automatic conversion presets. The browser controls and some codec options differ.

- **AMD64** uses [jlesage/handbrake v26.12.1](https://github.com/jlesage/docker-handbrake/releases/tag/v26.12.1) with HandBrake 1.11.2. The browser file manager can access the three media folders. Direct VNC is disabled.
- **ARM64** uses [junkerderprovinz/handbrake 1.3.3](https://github.com/junkerderprovinz/handbrake) with HandBrake 1.11.0 and a Selkies desktop. The sidebar file manager opens Watch. Use Umbrel Files to retrieve the results.

The web terminal is disabled. Neither desktop publishes a separate host port. Umbrel supplies HTTPS and authentication on port 18491. The app requests GPU access for [Intel Quick Sync](https://github.com/jlesage/docker-handbrake#intel-quick-sync-video) on compatible AMD64 systems. Select an Intel QSV encoder under **Video** if offered. The default automatic preset uses the CPU and works without a GPU.

[HandBrake documentation](https://handbrake.fr/docs/) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

The gallery shows the AMD64 desktop with a sample clip made from [Arif Rasheed’s photograph of the Maldives](https://unsplash.com/photos/6iroe-ytZOw). The icon comes from [Jocelyn Le Sage’s HandBrake template](https://github.com/jlesage/docker-templates/blob/master/jlesage/images/handbrake-icon.png).

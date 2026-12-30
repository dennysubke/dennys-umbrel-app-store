# Automatic Ripping Machine

A disc ripper for audio CDs and home video DVDs

**Experimental USB support · ARM 2.25.0 · Media · port 18999**

Physical drive compatibility on umbrelOS is still unverified. Please report your drive model, Umbrel hardware, umbrelOS version and test result in [issue #207](https://github.com/dennysubke/dennys-umbrel-app-store/issues/207). Omit passwords, serial numbers and personal information.

[Request #207](https://github.com/dennysubke/dennys-umbrel-app-store/issues/207) · [Upstream](https://github.com/automatic-ripping-machine/automatic-ripping-machine) · [User guide](https://github.com/automatic-ripping-machine/automatic-ripping-machine/wiki)

## Start with one drive

1. Attach one empty USB optical drive before starting the app. Avoid concurrent playback, USB passthrough to a VM and host automounts. Use an adequately powered drive.
2. Keep Umbrel login enabled. Open the app over HTTPS and sign in as **admin** with the password displayed by Umbrel. Use a unique password if you change it. The displayed value is the initial one. Sessions expire on restart.
3. In **Settings → General Info**, check the drive. Wait for the interface to be ready and leave the drive empty for at least six seconds. Insert a trusted audio CD or an unprotected home video DVD. Leave the default drive mode on Auto.
4. Use **History** and **View Logs** to check the result. Wait for completion before the next disc. To trigger jobs manually, set ARM_AUTO to false in Umbrel and use **Settings → General Info → Manual**. Never unplug a running drive. Stop the app before changing hardware, then start it from Umbrel.

No compatible drive means web-only mode. This includes missing host metadata, a device outside the cdrom group, ambiguous drives or a SCSI peripheral other than type 5. If the drive is missing, stop the app in Umbrel, check the power and USB cable, disconnect other optical drives, then start the app with an empty drive. Do not fix missing permissions by granting host privileges. Use only material you are entitled to copy.

## Storage

| Purpose | Container | Default location |
| --- | --- | --- |
| Configuration, abcde and Apprise | /etc/arm/config | data/config |
| SQLite history, logs and tool preferences | /home/arm | data/home |
| Raw and intermediate video | /home/arm/media/raw and /home/arm/media/transcode | data/home/media |
| Finished MKV files | /home/arm/media/completed | Downloads/Automatic Ripping Machine/Video |
| Audio tracks | /home/arm/music | Downloads/Automatic Ripping Machine/Music |

Choose dedicated, separate writable output folders in Umbrel. Keep private data outside both. Avoid remapping the library root. The app can change or remove files within each writable folder. Folder changes do not migrate existing media. Stop ARM and back up the full private data root plus both output folders separately before an update, storage change or uninstall. Restore matching folders and ownership with the app stopped. Preserve the SQLite files together.

The launcher checks free space before starting a job. On the same filesystem it checks for 3 GiB for CDs or 21 GiB for DVDs. On different filesystems it checks for 2 GiB or 11 GiB on each. This cannot guarantee sufficient room during a long job. Check both volumes and stop if space runs low. Keep the configured paths. The estimate assumes those defaults.

## Scope of this build

The selected drive is mapped read-only. The launcher polls the Linux tray status and checks pyudev properties. Host udev records are readable when a drive is present, including unrelated device metadata. The application cannot modify the host udev database. A blank disc or an unsupported type should not start a job. Do not rely on detection of data DVDs, as the DVD flag alone does not establish a video filesystem.

Video uses the direct HandBrake path with MAINFEATURE enabled, SKIP_TRANSCODE disabled and a 60-second minimum track duration. The upstream title scan can still select several tracks. Keep those settings. Disc labels supply fallback names, and manual editing is possible during the waiting period. No kernel mount, mounted-disc metadata lookup or poster extraction is required. Audio uses abcde and MusicBrainz. Metadata requests and optional notifications can leave the server. Treat settings and abcde configuration as trusted administrator input.

The app gets no generic SCSI devices. Blu-ray, encrypted media, data archives, hot-plugging, multiple optical drives and GPU offload are outside this build's supported test target. Do not assume compatibility with a specific USB bridge. A Docker read permission cannot guarantee that every optical control operation succeeds or is harmless.

## Maintenance

Keep the OCI index pinned. Check both platform manifests and review the Python adapter against each upstream change. The adapter checks VERSION and is copied through the top-level template mechanism. Keep launcher.py.template free of dollar substitutions. If a static access YAML file changes, stage a new filename and update Compose in the same revision so old installations cannot retain obsolete permissions. Test authenticated web access, database upgrades and physical media again.

# Automatic Ripping Machine

A disc ripper for audio CDs and home video DVDs

**Experimental optical drive support · Store package 2.25.0-patch.1 · ARM 2.25.0 · Media · port 18999**

Please report the drive models, Umbrel hardware, umbrelOS version and test results in [issue #207](https://github.com/dennysubke/dennys-umbrel-app-store/issues/207). Physical compatibility depends on the drive and controller. Omit passwords, serial numbers and personal information.

[Upstream](https://github.com/automatic-ripping-machine/automatic-ripping-machine) · [User guide](https://github.com/automatic-ripping-machine/automatic-ripping-machine/wiki)

## Start with empty drives

1. Stop the app before changing hardware. Connect one or two optical drives before starting ARM. Internal SATA/ATAPI and external USB drives can stay connected together. Avoid concurrent playback, USB passthrough to a VM and host automounts. Use an adequately powered drive.
2. Keep Umbrel login enabled. Open the app over HTTPS and sign in as **admin** with the password displayed by Umbrel. Sessions expire on restart. Updating preserves your existing password and data.
3. In **Settings → General Info → Disk Drives**, check the drive list. Leave the trays empty for at least six seconds after startup. Leave each drive on Auto. Insert a trusted audio CD or an unprotected home video DVD in one drive. Use only material you are entitled to copy.
4. Check **History** and **View Logs**. Wait for the job to finish and remove the disc before testing the other drive. To start jobs manually, set ARM_AUTO to false in Umbrel and click **Manual** on the desired drive in **Settings → General Info**.

## Missing drives

Check the **ARM drive check** line in the Umbrel app logs. For example, `sr0=ata sr1=usb` means both devices passed the host checks. Only share that line for troubleshooting. A scan in ARM cannot add hardware to a running container.

| Status | Meaning |
| --- | --- |
| `no-sr-devices` | Linux reported no supported optical device names at startup. Check power and connections with the app stopped. |
| `no-block-device`, `not-optical`, `no-device-id` | The device node or its SCSI identity could not be verified. |
| `unsupported-bus` | The device path does not identify a USB or ATA controller. |
| `not-cdrom-group`, `no-udev-cdrom` | The expected cdrom group or host udev optical metadata is missing. |
| `too-many-drives` | More than two eligible drives were found. Reduce the number before starting ARM. |

With zero or more than two eligible drives, ARM opens in web-only mode. An ineligible device does not block a valid one. Keep the existing container restrictions in place. Stop and start ARM in Umbrel after any hardware changes.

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

Each selected optical drive is mapped read-only. Independent tray checks feed a single running job. The launcher polls the Linux tray status and checks pyudev properties. Host udev records are readable when a drive is present, including unrelated device metadata. The application cannot modify the host udev database. A blank disc or an unsupported type should not start a job. Do not rely on detection of data DVDs, as the DVD flag alone does not establish a video filesystem.

Video uses the direct HandBrake path with MAINFEATURE enabled, SKIP_TRANSCODE disabled and a 60-second minimum track duration. The upstream title scan can still select several tracks. Keep those settings. Disc labels supply fallback names, and manual editing is possible during the waiting period. No kernel mount, mounted-disc metadata lookup or poster extraction is required. Audio uses abcde and MusicBrainz. Metadata requests and optional notifications can leave the server. Treat settings and abcde configuration as trusted administrator input.

The app gets no generic SCSI devices. Blu-ray, encrypted media, data archives, hot-plugging, concurrent jobs, more than two optical drives and GPU offload are outside this build's supported test target. Do not assume compatibility with a specific USB bridge. A Docker read permission cannot guarantee that every optical control operation succeeds or is harmless.

## Maintenance

Keep the OCI index pinned. Check both platform manifests and review the Python adapter against each upstream change. The adapter checks VERSION and is copied through the top-level template mechanism. Keep launcher.py.template free of dollar substitutions. Umbrel updates copy top-level templates. Keep the two-drive profile in pair.yml.template so an upgrade from 2.25.0 installs it. The original none.yml and optical.yml profiles are unchanged. Test authenticated web access, database upgrades and physical media again.

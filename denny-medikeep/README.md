# MediKeep on Umbrel

A family health record for medications, lab results and visits

## First sign-in

1. Trust the Umbrel HTTPS certificate on each device. Open MediKeep from your Umbrel home screen. Leave **Require Umbrel login** on.
2. Sign in to MediKeep as **admin** with the initial password displayed in Umbrel. On **Password Change Required**, enter it again under **Current Password**, set your own password and select **Set New Password**. The initial password only creates the first account.
3. Open **Patient Information** and replace the example details, including the birth date. Before importing records, check the selected patient above the dashboard tiles.
4. Consider enabling two-factor authentication in your account settings. Store the recovery codes somewhere private. Self-registration is off by default. An administrator can create additional accounts. Only share a patient profile with people who should have access.

## Using your records

- Add a lab result and attach its original document. Use **Vital Signs** and select a measurement to open the trend chart.
- Choose **Custom Reports** to select records and charts for an appointment. Check the patient and selected items before sharing a PDF.
- You can import DICOM files under **Imaging Studies**. Large studies need free disk space and temporary space. Upload smaller batches if a large archive fails.

On a phone, swipe across the vital signs table to reach the remaining measurements and row actions. The Umbrel package adds a small-screen scrolling rule to a temporary copy of the bundled page at startup. The image and your stored files stay unchanged.

## Backups and recovery

Open **Admin Dashboard → Backup Management**, create a full backup and download it. A full backup contains a PostgreSQL dump and uploaded files. Treat it as sensitive, unencrypted data. Keep an encrypted copy off the device and test recovery on a separate installation. A PDF report contains only the items you selected.

Set **TZ** in Umbrel's app settings before scheduling backups. It defaults to UTC. For German local time, choose `Europe/Berlin`. Review the next scheduled run in MediKeep.

Umbrel stores the database, attachments, backup archives and logs under `data/postgres`, `data/uploads`, `data/backups` and `data/logs`. Files in these directories can contain private information. Stop MediKeep before making a manual filesystem copy and keep the directories together. Back up your Umbrel recovery information separately. The app secret and database passwords depend on it. Restoring to a different Umbrel with different secrets can require reconfiguring integrations and two-factor authentication. Download a full backup before uninstalling.

## Connections and permissions

Only the authenticated Umbrel proxy exposes HTTPS on port 28427. The web service and PostgreSQL run as UID and GID 1000 with read-only root filesystems. PostgreSQL listens on a private network. MediKeep owns its database and has no cluster administrator privileges. This package requests no Umbrel file shares or Docker socket access.

The web service can make outbound connections. Self-registration, update alerts and the release popup start disabled. MediKeep still contacts GitHub to fetch release notes. Admin changes to these defaults persist in PostgreSQL. Only configure integrations and notification channels you trust. To connect Paperless or Papra at a private network address, set **ALLOW_PRIVATE_INTEGRATION_URLS** to **true** in Umbrel and use an address reachable from the container. This permits connections to private hosts for every user. Leave it off on shared installations unless all users are trusted.

## Credits and support

[MediKeep 0.76.1](https://github.com/afairgiant/MediKeep/releases/tag/v0.76.1) · [User guide](https://github.com/afairgiant/MediKeep/wiki/User-Guide) · [Admin guide](https://github.com/afairgiant/MediKeep/wiki/Admin-Guide) · [Store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

MediKeep and its [original icon](https://github.com/afairgiant/MediKeep/blob/v0.76.1/frontend/public/medikeep-icon.svg) are by Alex Fair. The gallery shows fictional records in the release build. The store icon places the original vector artwork on a light background. See the [copyright notice](NOTICE) and [Apache License 2.0](LICENSE).

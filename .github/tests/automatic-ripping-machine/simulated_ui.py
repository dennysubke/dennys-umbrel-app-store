"""Integration check in the pinned ARM image with a disposable DB and fake pyudev devices."""
import importlib.util
import os
import secrets
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pyudev

sys.path.insert(0, "/opt/arm")
os.environ.update(ARM_BOOT_PASSWORD=secrets.token_hex(24), ARM_DRIVE="sr0", ARM_SCSI_INODE="100",
                  ARM_DRIVE2="sr2", ARM_SCSI_INODE2="200")
spec = importlib.util.spec_from_file_location("adapter", "/opt/umbrel-arm.py")
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
adapter.prepare()
subprocess.run(["git", "-C", "/opt/arm", "rev-parse", "--verify", "HEAD"],
               check=True, stdout=subprocess.DEVNULL)


def device(context, node):
    bus = {"/dev/sr0": "ata", "/dev/sr2": "usb"}[node]
    props = {
        "DEVNAME": node, "ID_BUS": bus, "ID_CDROM": "1", "ID_CDROM_CD": "1",
        "ID_VENDOR_ENC": "Fixture", "ID_MODEL_ENC": bus, "ID_SERIAL": "test-" + bus,
        "ID_SERIAL_SHORT": "TEST-" + bus,
    }
    if bus == "usb":
        props.update(ID_CDROM_MEDIA="1", ID_CDROM_MEDIA_TRACK_COUNT_AUDIO="9")
    else:
        props.update(ID_CDROM_DVD="1", ID_CDROM_MEDIA="1", ID_CDROM_MEDIA_DVD="1",
                     ID_FS_LABEL="HOME_VIDEO")
    return SimpleNamespace(device_node=node, properties=props, items=props.items)


def medium(node):
    return adapter.classify(device(None, node).properties)


with patch.object(pyudev.Devices, "from_device_file", side_effect=device):
    app = adapter.create_app()
    from arm.ui.settings import DriveUtils
    from arm.ui.forms import SystemInfoDrives
    from flask import render_template
    with app.test_request_context("/settings", base_url="https://umbrel.local/"):
        DriveUtils.drives_update()
        drives = DriveUtils.get_drives()
        assert len(drives) == 2 and not any(d.stale for d in drives)
        by_bus = {d.connection: d for d in drives}
        assert by_bus["ata"].mount == "/dev/sr0" and by_bus["usb"].mount == "/dev/sr2"
        html = render_template("settings/drives.html", drives=drives, form_drive=SystemInfoDrives())
        assert "/dev/sr0" in html and "/dev/sr2" in html

        with patch.object(adapter, "probe", side_effect=medium), \
                patch.object(adapter, "space_available", return_value=True), \
                patch.object(adapter.subprocess, "Popen") as start:
            assert not adapter.start_job(drive_id="99")
            assert not adapter.start_job(drive_id="../sr0")
            assert adapter.start_job(drive_id=str(by_bus["usb"].drive_id))
            assert start.call_args.args[0][-3:] == ["job", "/dev/sr2", "music"]
            start.return_value.poll.return_value = None
            assert not adapter.start_job("/dev/sr0")
            start.return_value.poll.return_value = 0
            assert adapter.start_job("/dev/sr0")
            assert start.call_args.args[0][-3:] == ["job", "/dev/sr0", "dvd"]
            assert start.call_count == 2

    # Exercise ARM's actual command-line entry, job creation and history. Only the
    # device, metadata service, notifications and physical extraction are simulated.
    from arm.ripper import main
    with (patch.object(adapter, "probe", side_effect=medium),
          patch("arm.models.system_drives._tray_status", return_value=4),
          patch.dict(main.cfg.arm_config, AUTO_EJECT=False, MANUAL_WAIT=False),
          patch.object(main.music_brainz, "main"),
          patch.object(main.utils, "notify"),
          patch.object(main.utils, "scan_emby"),
          patch.object(main.utils, "rip_music", return_value=True) as audio,
          patch.object(main.arm_ripper, "rip_visual_media") as video):
        for node, kind in [("/dev/sr2", "music"), ("/dev/sr0", "dvd")]:
            # Production jobs run in separate processes. Restore the worker hooks in between.
            with (patch.object(main.logger, "setup_job_log", main.logger.setup_job_log),
                  patch.object(main.identify, "identify", main.identify.identify)):
                adapter.worker(node, kind)
        audio.assert_called_once()
        video.assert_called_once()
    with app.app_context():
        jobs = main.Job.query.all()
        assert len(jobs) == 2 and all(j.status == main.JobState.SUCCESS.value for j in jobs)
        assert {(j.devpath, j.disctype) for j in jobs} == {("/dev/sr2", "music"), ("/dev/sr0", "dvd")}

print("Verified simulated ARM settings, rescan, job selection, single-job limit and CD/DVD history.")

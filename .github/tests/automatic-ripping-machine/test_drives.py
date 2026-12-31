"""Simulate Linux drive topologies without device privileges or real discs."""
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


APP = Path(__file__).resolve().parents[3] / "denny-automatic-ripping-machine"
launcher = ModuleType("adapter")
launcher.__file__ = str(APP / "launcher.py.template")
exec(compile(Path(launcher.__file__).read_text(), launcher.__file__, "exec"), vars(launcher))


class DriveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for directory in ("sys/class/block", "dev", "run/udev/data"):
            (self.root / directory).mkdir(parents=True)
        self.nodes = {}

    def add(self, nr, bus, *, scsi=5, udev=True, gid=24, real_minor=None):
        sr = "sr" + str(nr)
        node = self.root / "sys/class/block" / sr
        node.mkdir()
        target = self.root / "sys/devices/pci" / bus / f"host{nr}" / "target"
        target.mkdir(parents=True)
        (target / "type").write_text(f"{scsi}\n")
        (node / "device").symlink_to(target)
        (node / "dev").write_text(f"11:{nr}\n")
        device = self.root / "dev" / sr
        device.touch()
        device.with_suffix(".gid").write_text(str(gid))
        minor = nr if real_minor is None else real_minor
        device.with_suffix(".num").write_text(f"b:{minor:x}")
        if udev:
            (self.root / f"run/udev/data/b11:{nr}").write_text("E:ID_CDROM=1\n")
        self.nodes["/dev/" + sr] = target

    def detect(self):
        # Substitute only host paths and simulated block metadata in a private copy.
        script = (APP / "exports.sh").read_text().replace(
            "sys=/sys dev=/dev run=/run/udev/data",
            'sys="$PWD/sys" dev="$PWD/dev" run="$PWD/run/udev/data"'
        ).replace("! -b $dev/$sr", "! -f $dev/$sr")
        mock_host = """
getent() { echo 'cdrom:x:24:'; }
stat() {
    case $2 in
        %g) cat "$3.gid" ;;
        %t:%T) cat "$3.num" ;;
        *) command stat "$@" ;;
    esac
}
"""
        result = subprocess.run(["bash", "-euo", "pipefail", "-c",
                                 mock_host + script + "\nenv | grep '^APP_DARM_'"],
                                cwd=self.root, text=True, capture_output=True, check=True)
        values = dict(line.split("=", 1) for line in result.stdout.splitlines())
        return {key.removeprefix("APP_DARM_"): value for key, value in values.items()}

    def check(self, expected):
        v = self.detect()
        self.assertEqual(v["ACCESS"], ["none", "optical", "pair"][len(expected)], v)
        self.assertEqual(v["GROUP"], "24" if expected else "none")
        env = {}
        for suffix in ("", "2"):
            env["ARM_DRIVE"+suffix] = v["SR"+suffix]
            env["ARM_SCSI_INODE"+suffix] = v["INODE"+suffix]
        with patch.dict(os.environ, env):
            drives = launcher.configured_drives()
        self.assertEqual(drives, {n: str(self.nodes[n].stat().st_ino) for n in expected})
        return v["STATUS"]

    def test_empty(self):
        self.assertEqual(self.check([]), "no-sr-devices")

    def test_internal(self):
        self.add(0, "ata2")
        self.assertEqual(self.check(["/dev/sr0"]), "sr0=ata")

    def test_external(self):
        self.add(1, "usb3")
        self.assertEqual(self.check(["/dev/sr1"]), "sr1=usb")

    def test_mixed(self):
        self.add(0, "ata2")
        self.add(1, "usb3")
        self.assertEqual(self.check(["/dev/sr0", "/dev/sr1"]), "sr0=ata sr1=usb")

    def test_external_first_and_changed_identity(self):
        self.add(0, "usb1")
        self.add(2, "ata1")
        self.check(["/dev/sr0", "/dev/sr2"])
        paths = {k: str(v.stat().st_ino) for k, v in self.nodes.items()}
        def path(value):
            if value == "/sys/class/block":
                return self.root / "sys/class/block"
            return Path(value)
        real_lstat = os.lstat
        def fake_lstat(value, *args, **kwargs):
            if value in paths:
                return SimpleNamespace(st_mode=stat.S_IFBLK, st_rdev=os.makedev(11, int(value[-1])))
            return real_lstat(value, *args, **kwargs)
        with patch.object(launcher, "DRIVES", paths), patch.object(launcher, "Path", path), \
                patch.object(os, "lstat", fake_lstat), patch.object(os, "access", return_value=True):
            for node in paths:
                launcher.validate(node)
            paths["/dev/sr2"] = "9999999"
            with self.assertRaises(RuntimeError):
                launcher.validate("/dev/sr2")
            with self.assertRaises(RuntimeError):
                launcher.validate("/dev/sda")

    def test_ineligible_drive_does_not_hide_valid_drive(self):
        self.add(0, "ata1", scsi=0)
        self.add(1, "usb1", gid=0)
        self.add(2, "usb2", udev=False)
        self.add(3, "virtual")
        self.add(4, "usb3", real_minor=5)
        self.add(5, "ata2")
        self.assertEqual(self.check(["/dev/sr5"]),
                         "sr0=not-optical sr1=not-cdrom-group sr2=no-udev-cdrom "
                         "sr3=unsupported-bus sr4=not-optical sr5=ata")

    def test_too_many(self):
        for i in range(3):
            self.add(i, f"ata{i+1}")
        self.assertIn("too-many-drives", self.check([]))

    def test_reject_duplicate_and_untrusted_paths(self):
        for sr, inode in [("sr0", "57"), ("sr1", "56"), ("sda", "57"), ("../sr1", "57"),
                          ("sr1", "bad"), ("sr1", "none")]:
            with patch.dict(os.environ, ARM_DRIVE="sr0", ARM_SCSI_INODE="56",
                            ARM_DRIVE2=sr, ARM_SCSI_INODE2=inode):
                with self.assertRaises(RuntimeError):
                    launcher.configured_drives()

    def test_separate_trays_and_no_boot_replay(self):
        a, b = launcher.Insertion(), launcher.Insertion()
        for state in ("music", "music", "music"):
            self.assertFalse(a.feed(state))
        for state in ("empty", "empty", "music"):
            self.assertFalse(b.feed(state))
        self.assertFalse(a.feed("music"))
        self.assertTrue(b.feed("music"))
        self.assertFalse(b.feed("music"))
        for state in ("empty", "empty", "dvd"):
            self.assertFalse(a.feed(state))
        self.assertTrue(a.feed("dvd"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

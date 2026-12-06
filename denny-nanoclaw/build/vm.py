"""Run NanoClaw's guest with its own disk and container engine."""
import base64
import fcntl
import http.client
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import socket
import subprocess
import sys
import time

PACKAGE = Path(__file__).resolve().parent
STATE = Path("/state")
RUN = Path("/tmp/nanoclaw")


def make_seed(password):
    password_hash = subprocess.check_output(
        ["openssl", "passwd", "-6", "-stdin"], input=password.encode() + b"\n"
    ).strip()
    (RUN / "credentials").write_bytes(b"nanoclaw:" + password_hash + b"\n")
    (RUN / "user-data").write_bytes((PACKAGE / "cloud-config").read_bytes())
    (RUN / "meta-data").write_text("instance-id: denny-nanoclaw\nlocal-hostname: nanoclaw\n")
    subprocess.run(
        ["genisoimage", "-quiet", "-R", "-V", "cidata", "-o", "seed.iso",
         "user-data", "meta-data", "credentials"], cwd=RUN, check=True
    )


def kvm_available():
    try:
        with open("/dev/kvm", "rb+", buffering=0) as device:
            return fcntl.ioctl(device, 0xAE00) == 12  # KVM_GET_API_VERSION
    except OSError:
        return False


def guest_command():
    arch = platform.machine()
    kvm = kvm_available()
    accel = "kvm" if kvm else "tcg"
    print(f"Booting {arch} guest using {accel}", flush=True)
    command = [f"qemu-system-{arch}", "-accel", accel, "-cpu", "host" if kvm else "max"]
    if arch == "aarch64":
        variables = STATE / "efi-vars.fd"
        if not variables.exists():
            shutil.copyfile("/usr/share/AAVMF/AAVMF_VARS.fd", variables.with_suffix(".tmp"))
            variables.with_suffix(".tmp").replace(variables)
        command += ["-machine", "virt", "-drive", "if=pflash,unit=0,format=raw,readonly=on,file=/usr/share/AAVMF/AAVMF_CODE.fd",
                    "-drive", f"if=pflash,unit=1,format=raw,file={variables}"]
    elif arch != "x86_64":
        raise RuntimeError(f"Unsupported guest architecture: {arch}")
    return command + [
        "-m", "4096", "-smp", "2", "-display", "none", "-serial", "stdio", "-monitor", "none",
        "-qmp", f"unix:{RUN}/qmp,server=on,wait=off",
        "-drive", f"if=virtio,format=qcow2,file={STATE}/guest.qcow2,discard=unmap",
        "-drive", f"if=virtio,format=raw,readonly=on,file={RUN}/seed.iso",
        "-drive", f"if=virtio,format=raw,readonly=on,file={PACKAGE}/release.iso",
        "-device", "virtio-rng-pci", "-netdev",
        "user,id=lan,ipv6=off,hostfwd=tcp:0.0.0.0:8080-:8080",
        "-device", "virtio-net-pci,netdev=lan,romfile=",
    ]


def power_down():
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(4)
        sock.connect(str(RUN / "qmp"))
        with sock.makefile("rwb", buffering=0) as stream:
            json.loads(stream.readline())  # QMP greeting
            for command in ["qmp_capabilities", "system_powerdown"]:
                stream.write(json.dumps({"execute": command}).encode() + b"\n")
                while True:
                    message = json.loads(stream.readline())
                    if "return" in message:
                        break
                    if "error" in message:
                        raise RuntimeError(message["error"])


def main():
    os.umask(0o077)
    RUN.mkdir(exist_ok=True)
    stopping = False

    def stop(_signal, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    with (STATE / "vm.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        disk = STATE / "guest.qcow2"
        if not disk.exists():
            temporary = STATE / "guest.partial"
            shutil.copyfile(PACKAGE / "base.qcow2", temporary)
            subprocess.run(["qemu-img", "resize", "-q", "-f", "qcow2", str(temporary), "48G"], check=True)
            temporary.replace(disk)
        make_seed(os.environ.pop("APP_PASSWORD"))
        if stopping:
            return 0
        with subprocess.Popen(guest_command()) as guest:
            while guest.poll() is None and not stopping:
                time.sleep(0.5)
            if guest.poll() is None:
                try:
                    power_down()
                    guest.wait(timeout=95)
                except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
                    print(f"Guest shutdown: {error}", file=sys.stderr)
                    guest.terminate()
            return guest.wait()


if __name__ == "__main__":
    if sys.argv[1:] == ["health"]:
        auth = base64.b64encode(("nanoclaw:" + os.environ["APP_PASSWORD"]).encode()).decode()
        for path in ("/console/token", "/dashboard/"):
            http = http.client.HTTPConnection("127.0.0.1", 8080, timeout=2)
            http.request("GET", path, headers={"Authorization": "Basic " + auth})
            status = http.getresponse().status
            http.close()
            if status != 200:
                sys.exit(1)
        sys.exit(0)
    sys.exit(main())

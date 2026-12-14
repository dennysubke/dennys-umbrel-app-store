"""Initialize a private NZBGet config once, then run the upstream server."""
import os
from pathlib import Path
import tempfile

os.umask(0o077)
app = Path("/app/nzbget")
config = Path("/config/nzbget.conf")
password = os.environ.pop("INITIAL_PASSWORD")

if not config.exists():
    if len(password) < 12 or any(c in password for c in "\r\n"):
        raise SystemExit("Missing or invalid Umbrel app password")
    settings = {
        "MainDir": "/config",
        "DestDir": "/downloads/NZBGet/completed",
        "InterDir": "/downloads/NZBGet/intermediate",
        "NzbDir": "/downloads/NZBGet/nzb",
        "ControlUsername": "nzbget",
        "ControlPassword": password,
        "AuthorizedIP": "",
        "CertCheck": "yes",
        "UpdateCheck": "none",
        "UnrarCmd": "/usr/bin/unrar",
        "SevenZipCmd": "/usr/bin/7z",
        "WriteBuffer": "1024",
        "ArticleCache": "64",
        "OutputMode": "log",
    }
    template = (app / "share/nzbget/nzbget.conf").read_text()
    with tempfile.NamedTemporaryFile(mode="w", dir=config.parent, delete=False) as out:
        for line in template.splitlines():
            # Never contact the sample provider. Add the first server in Settings.
            if line.startswith("Server1."):
                continue
            key, sep, _ = line.partition("=")
            if sep and key in settings:
                line = key + "=" + settings.pop(key)
            print(line, file=out)
    if settings:
        Path(out.name).unlink()
        raise SystemExit("Unexpected upstream config template")
    os.replace(out.name, config)

if not any(line.startswith("ControlPassword=") and line.split("=", 1)[1].strip()
           for line in config.read_text().splitlines()):
    raise SystemExit("Set a non-empty ControlPassword in nzbget.conf before starting")
config.chmod(0o600)
os.execv(app / "nzbget", ["nzbget", "-s", "-c", str(config), "-o", "OutputMode=log"])

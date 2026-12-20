"""Install versioned upstream models or start the isolated translation API."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
CACHE = Path("/models")
STATUS = Path("/status/setup.json")
INDEX = {code: files for code, *files in map(str.split, (HERE / "languages.txt").read_text().splitlines())}
DIGESTS = {name: digest for digest, name in map(str.split, (HERE / "sha256.txt").read_text().splitlines())}
DEFAULT = "en,de,es,fr,it,nl,pl,pt"


def selection(raw):
    codes = {s.strip().lower() for s in raw.split(",") if s.strip()}
    if codes == {"all"}:
        codes = set(INDEX)
    codes.add("en")  # Argos uses English for most indirect pairs.
    if len(codes) < 2 or codes - INDEX.keys():
        raise ValueError("Select at least one supported language besides English.")
    files = {f for lang in codes for f in INDEX[lang]}
    if {"es", "pt"} <= codes:
        files.update(("translate-es_pt-1_0.argosmodel", "translate-pt_es-1_0.argosmodel"))
    return sorted(files)


def progress(state, done, total, name=""):
    tmp = STATUS.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(state=state, done=done, total=total, name=name)))
    tmp.replace(STATUS)


def install(name):
    """Only publish a model after the entire download and extraction succeeded."""
    sbd = name.endswith(".onnx")
    base = ("https://github.com/LibreTranslate/MiniSBD/releases/download/v0.0.1/"
            if sbd else "https://argos-net.com/v1/")
    with tempfile.TemporaryDirectory(dir=CACHE, prefix=".download-") as directory:
        archive = Path(directory) / "download"
        digest = sha256()
        # argos-net.com requires an application user agent for model downloads.
        request = Request(base + name, headers={"User-Agent": "LocalTranslator/1.11.0"})
        with urlopen(request, timeout=120) as response, archive.open("wb") as target:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                target.write(chunk)
            if int(response.headers.get("Content-Length", target.tell())) != target.tell():
                raise ValueError("Incomplete download")
        if not archive.stat().st_size or (name in DIGESTS and digest.hexdigest() != DIGESTS[name]):
            raise ValueError("Invalid model checksum")
        if sbd:
            archive.replace(CACHE / name)
            return
        with ZipFile(archive) as package:
            package.extractall(Path(directory) / "package")
        (meta,) = (Path(directory) / "package").glob("*/metadata.json")
        info = json.loads(meta.read_text())
        if not name.startswith(f"translate-{info['from_code']}_{info['to_code']}-"):
            raise ValueError("Wrong language pair")
        if not (meta.parent / "model/model.bin").is_file():
            raise ValueError("Incomplete translation model")
        meta.parent.replace(CACHE / name)


def download(files):
    for leftover in CACHE.glob(".download-*"):
        if leftover.is_dir() and not leftover.is_symlink():
            shutil.rmtree(leftover)
    for i, name in enumerate(files):
        delay = 5
        while not (CACHE / name).exists():
            progress("downloading", i, len(files), name)
            print(f"Installing {name} ({i + 1}/{len(files)})", flush=True)
            try:
                install(name)
            except Exception as error:
                print(f"{name}: {error}. Retrying in {delay}s.", flush=True)
                progress("retry", i, len(files), name)
                time.sleep(delay)
                delay = min(delay * 2, 300)
    progress("ready", len(files), len(files))
    print(f"Ready. Cached {len(files)} model files.", flush=True)


def serve(files):
    # The API has a read-only model cache and no route to the internet.
    while not all((CACHE / name).exists() for name in files):
        time.sleep(2)
    root = Path(os.environ["XDG_DATA_HOME"]) / "argos-translate"
    for folder in ("packages", "minisbd"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    for name in files:
        dest = root / ("minisbd" if name.endswith(".onnx") else "packages") / name
        dest.unlink(missing_ok=True)
        dest.symlink_to(CACHE / name)
    Path(os.environ["PROMETHEUS_MULTIPROC_DIR"]).mkdir(exist_ok=True)
    os.execv("/app/venv/bin/gunicorn", [
        "gunicorn", "-c", "scripts/gunicorn_conf.py", "--workers", "1",
        "--timeout", "300", "--max-requests", "250", "--bind", "0.0.0.0:5000",
        "--forwarded-allow-ips=*", "wsgi:app()",
    ])


if __name__ == "__main__":
    setup = sys.argv[1] == "download"
    try:
        files = selection(os.environ.get("LANGUAGES") or DEFAULT)
    except ValueError as error:
        if setup:
            progress("invalid", 0, 0)
        sys.exit(str(error))
    (download if setup else serve)(files)

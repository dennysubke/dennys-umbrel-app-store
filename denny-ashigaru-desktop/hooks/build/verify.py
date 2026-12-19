"""Verify the upstream signed release before executing any AppImage code."""
from hashlib import file_digest
from pathlib import Path
import os
import subprocess

from bitcoin.signmessage import BitcoinMessage, VerifyMessage

REPO = "linkinparkrulz/ashigaru-desktop"
COMMIT = "1ef32b8999bf3e5bc38f755e64fe0e9192369fda"
SIGNER = "1K8CDoBYWBuaeAhejLAk5hiACAgbbPnDCJ"
CODE = "PM8TJM51x2mDd85CzEgVc2y7vdyB3eBj93JVjVtCt6PZtmfzhFzYPMXYBXh28zthWhVKGjVQZPT1MKxGxEtfenLYEkuc5GhoWtMzQCF8c8mrckYFM7r1"
IMAGES = {
    "amd64": ("x86_64", "12a84e06e5372bb2d7257a0d6484ea87fc80fb1e70e96b3e467b57ced6af26ec"),
    "arm64": ("aarch64", "d18f6bfd54d0bdca484c445f35d62a5ecc33da901e7eef0c33f2d3799f18f77b"),
}
VERSION = os.environ["ASHIGARU_VERSION"]


def fetch(name, digest):
    url = f"https://github.com/{REPO}/releases/download/v{VERSION}/{name}"
    subprocess.run([
        "curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
        "--connect-timeout", "20", "--max-time", "900", "--retry", "4",
        "-o", name, url,
    ], check=True)
    path = Path(name)
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise SystemExit(f"Unexpected digest for {name}")
    return path


def verify_release():
    target = os.environ["TARGETARCH"]
    if target not in IMAGES or subprocess.check_output(["dpkg", "--print-architecture"], text=True).strip() != target:
        raise SystemExit(f"Unsupported or mismatched architecture {target}")
    cpu, digest = IMAGES[target]
    name = f"Ashigaru-{VERSION}-{cpu}.AppImage"
    sums_hash = "7eb86441f651164a4d2542beaeefa843bba2519f785cee77e4a5fd6983dc53ce"
    sums = fetch("SHA256SUMS", sums_hash).read_text(encoding="ascii")
    message = fetch("MESSAGE.txt", "9b8f7ebf447b94a36b886b2b0450c5b0b7919238ea3c7fd9a577870bfa6b5718").read_text(encoding="ascii")
    block = fetch("RELEASE-BIP47-SIGNATURE.txt", "f290acfe6c0688a7862cb1dbd9857c7a3307a4b654c0de498505247842d81367").read_text(encoding="utf-8-sig")
    expected = "\n".join([
        "Ashigaru release attestation", f"Repo: github.com/{REPO}", f"Version: {VERSION}",
        f"Tag: v{VERSION}", f"Commit: {COMMIT}", f"SHA256(SHA256SUMS): {sums_hash}",
    ])
    if message.removesuffix("\n") != expected:
        raise SystemExit("Incorrect release identity or checksum commitment")
    # The 2.0.1 signer appends the release payment code to MESSAGE.txt.
    # Require the entire signed payload, including that exact code and separator.
    signed = f"{expected}\n\nBIP47: {CODE}"
    envelope = (
        "-----BEGIN BITCOIN SIGNED MESSAGE-----\n"
        f"{signed}\n"
        "-----BEGIN BITCOIN SIGNATURE-----\n"
        "Version: Bitcoin-qt (1.0)\n"
        f"Address: {SIGNER}\n\n"
    )
    if not block.startswith(envelope):
        raise SystemExit("Unexpected signed release message or signing identity")
    signature, separator, tail = block[len(envelope):].partition("\n-----END BITCOIN SIGNATURE-----")
    if not separator or tail.strip() or not VerifyMessage(SIGNER, BitcoinMessage(signed), signature):
        raise SystemExit("Release signature does not match the pinned notification address")
    if sums.splitlines().count(f"{digest}  {name}") != 1:
        raise SystemExit("AppImage pin does not match the signed release")
    fetch(name, digest).rename("release.AppImage")
    print(f"Verified signed Ashigaru Desktop {VERSION} for {target}, commit {COMMIT}")


if __name__ == "__main__":
    verify_release()

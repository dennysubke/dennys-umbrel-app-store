# SPDX-License-Identifier: GPL-2.0-only
# Modified for Umbrel, 2026-12-28: play dimensionless MP4 links as video.
# Based on Matszwe02/ytdlp_web_player v1.3.4, src/static/script.js.
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Leave the image and persistent cache untouched across upgrades.
work = Path(tempfile.mkdtemp(prefix="player-", dir="/tmp")) / "app"
shutil.copytree("/app", work)
os.chdir(work)
script = work / "static/script.js"
text = script.read_text()
changes = {
    "if (info['height'] == null && info['width'] == null) quality = 'audio';": """
        if (info.height == null && info.width == null) {
            const mp4 = originalUrl?.split(/[?#]/)[0].toLowerCase().endsWith('.mp4');
            quality = mp4 && urlParams.get('quality') !== 'audio' ? '1' : 'audio';
        }""",
    'let videoType = info.sources[url.quality];': """
    if (!usesHls && url.quality === '1' && info.height == null && info.width == null)
        return [`/download?url=${url.encodedUrl}`, 'video/mp4'];
    let videoType = info.sources[url.quality];""",
}
for before, after in changes.items():
    if text.count(before) != 1:
        raise RuntimeError("Review MP4 support against the updated player")
    text = text.replace(before, after)
script.write_text(text)
os.execv(sys.executable, [sys.executable, "main.py"])

"""Populate the empty CI container using the upstream RSS parser and downloader."""
import io
import time
import wave
from unittest.mock import patch

import app

feed = "https://example.org/podcore/feed.xml"
rss = b"""<rss version="2.0"><channel><title>Field Notes</title>
<item><title>A quiet morning</title><guid>test-1</guid>
<enclosure type="audio/wav" url="https://example.org/podcore/one.wav"/></item>
<item><title>Next week</title><guid>test-2</guid>
<enclosure type="audio/wav" url="https://example.org/podcore/two.wav"/></item>
</channel></rss>"""
data = io.BytesIO()
with wave.open(data, "wb") as wav:
    wav.setparams((1, 2, 8000, 0, "NONE", "NONE"))
    wav.writeframes(bytes(8000 * 2 * 15))
with app.db() as db:
    assert not db.execute("SELECT 1 FROM shows").fetchone()
    assert not db.execute("SELECT 1 FROM account").fetchone()
    assert app.save_feed(db, feed, *app.parse_feed(rss, feed), int(time.time()), {}) == (1, 2)
    db.execute("UPDATE episodes SET status='downloading' WHERE id=1")
    episode = db.execute("SELECT * FROM episodes WHERE id=1").fetchone()

# Only this short-lived fixture process substitutes the HTTP response.
# Exercise the real validation, storage, rename and database update.
class Audio(io.BytesIO):
    def getheader(self, name, default=None):
        headers = {"Content-Type": "audio/wav", "Content-Length": str(len(self.getvalue()))}
        return headers.get(name, default)

audio = Audio(data.getvalue())
with patch.object(app, "source_open", return_value=(audio, audio, episode["url"])):
    app.transfer(episode)
assert (app.MEDIA / "1.wav").read_bytes() == data.getvalue()
print("Parsed the RSS fixture and saved a 15-second silent WAV")

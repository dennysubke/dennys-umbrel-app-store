"""Publish a synthetic podcast on the disposable Umbrel host. No external accounts."""
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

from playwright.sync_api import sync_playwright

origin = f"https://{sys.argv[1]}:8041"
first = sys.argv[2] == "create"
password = sys.stdin.read().strip()
changed = password + "-updated"
fixture = Path(os.environ["RUNNER_TEMP"]) / "castopod"
views = fixture / "views"
views.mkdir(exist_ok=True)
show = "North Sea Radio"
admin = "/cp-admin/podcasts/1"
episodes = [
    ("The sound of a working harbour", "harbour", "A walk among the winches and wooden piers of the old fishing port."),
    ("A lighthouse after dark", "lighthouse", "Meet the keepers who once brought ships home in the fog."),
    ("Where the river meets the sea", "river", "We follow the tide across a salt marsh and listen for the first birds of spring."),
]

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    page = browser.new_page(base_url=origin, viewport={"width": 1330, "height": 900},
                            device_scale_factor=1.5, locale="en-US")
    page.set_default_timeout(15000)
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())

    def visit(path):
        response = page.goto(origin + path, wait_until="domcontentloaded")
        assert response.ok, (path, response.status)
        assert page.url.startswith(origin + "/"), path

    def capture(name):
        page.evaluate("document.fonts.ready")
        page.mouse.move(1, 1)
        page.wait_for_timeout(650)
        page.screenshot(path=views / (name + ".png"), animations="disabled")

    def submit(path, fields, target):
        visit(path)
        fields["csrf_test_name"] = page.locator("input[name=csrf_test_name]").first.input_value()
        response = page.request.post(origin + path, multipart=fields, headers={"Referer": origin + path})
        dest = urlsplit(response.url).path.rstrip("/")
        print("Form", path, response.status, dest, flush=True)
        if not response.ok or dest != target:
            # Show only form validation messages from the synthetic podcast.
            from html import unescape
            notice = re.sub(r"<[^>]*>", " ", response.text())
            print("Validation:", " ".join(unescape(notice).split())[:1800])
            raise AssertionError((path, dest, target))

    def artwork(width, height, index=0):
        # Synthetic square cover and matching panoramic banner for upload tests.
        canvas = browser.new_page(viewport={"width": width, "height": height})
        canvas.set_content("""<style>body{margin:0;background:#002f38;color:#ffefb8;overflow:hidden}
        h1{position:absolute;left:6vw;top:6vw;font:bold 16vw/.88 sans-serif;letter-spacing:-.06em;margin:0}
        svg{width:100%;height:100%;display:block}@media(min-aspect-ratio:2/1){h1{display:none}}</style>
        <svg viewBox="0 0 1500 1500" preserveAspectRatio="xMidYMax slice">
        <circle cx="1110" cy="1060" r="290" fill="#ff865b"/>
        <path fill="#f3d9a1" d="M0 1160L450 1080 700 980 1100 1190 1500 1090V1500H0"/>
        <path fill="#29ad9a" d="M0 1200Q350 950 790 1200T1600 1180V1500H0"/>
        <path fill="#006779" d="M0 1290Q360 1460 850 1250T1600 1280V1500H0"/>
        <path fill="#003544" d="M0 1480Q430 1190 800 1400T1600 1390V1500H0"/></svg>
        <h1>North<br>Sea<br>Radio</h1>""")
        if index:
            canvas.locator("body").evaluate("(el, deg) => el.style.filter = 'hue-rotate(' + deg + 'deg)'",
                                            [0, -42, 69, 12][index])
        content = canvas.screenshot(type="jpeg", quality=94)
        canvas.close()
        return {"name": "art.jpg", "mimeType": "image/jpeg", "buffer": content}

    assert page.request.get(origin + "/cp-install").status == 404
    visit("/cp-admin")
    page.locator('input[name="email"]').fill("owner@example.org" if sys.argv[2] == "email" else "admin@castopod.invalid")
    page.locator('input[name="password"]').fill(password if first else changed)
    page.locator('form button[type="submit"]').first.click()
    page.wait_for_url(re.compile(r"/cp-admin/?$"))
    assert any(c["secure"] and c["httpOnly"] and c["name"] == "castopod_session"
               for c in page.context.cookies())
    print("Signed in over HTTPS", sys.argv[2], flush=True)

    if first:
        submit("/cp-admin/podcasts/new", {
            "cover": artwork(1500, 1500), "banner": artwork(1800, 600),
            "title": show, "handle": "northsea", "language": "en", "category": "1",
            "description": "Field recordings and conversations from the North Sea coast. A new story every Sunday.",
            "type": "episodic", "medium": "podcast", "parental_advisory": "clean",
            "owner_name": "North Sea Radio", "owner_email": "studio@example.org",
            "is_owner_email_removed_from_feed": "yes", "publisher": "Harbour Studio",
            "copyright": "", "location_name": "", "verify_txt": "", "custom_rss": "",
        }, admin)
        submit(admin + "/publish", {"publication_method": "now", "message": "Welcome to North Sea Radio!"}, admin)
        for index, (title, slug, description) in enumerate(episodes, 1):
            episode = f"{admin}/episodes/{index}"
            submit(admin + "/episodes/new", {
                "audio_file": {"name": slug + ".mp3", "mimeType": "audio/mpeg",
                               "buffer": (fixture / "episode.mp3").read_bytes()},
                # Castopod validates the multipart file fields even when optional.
                "cover": artwork(1500, 1500, index),
                "transcript-choice": "upload-file", "chapters-choice": "upload-file",
                "transcript_file": {"name": "intro.srt", "mimeType": "application/x-subrip",
                                    "buffer": b"1\n00:00:00,000 --> 00:00:03,000\n[Music]\n\n"},
                "chapters_file": {"name": "chapters.json", "mimeType": "application/json",
                                  "buffer": b'{"version":"1.2.0","chapters":[{"startTime":0,"title":"Intro"}]}'},
                "title": title, "slug": slug, "description": description, "description_footer": "",
                "type": "full", "parental_advisory": "clean", "episode_number": str(index),
                "season_number": "1", "location_name": "", "custom_rss": "",
            }, episode)
            submit(episode + "/publish", {"publication_method": "now", "message": description}, episode)
        time.sleep(2)
        for name, path in [("admin", admin), ("episodes", admin + "/episodes"),
                           ("editor", admin + "/episodes/3/edit"), ("platforms", admin + "/platforms"),
                           ("show", "/@northsea"), ("listen", "/@northsea/episodes"),
                           ("player", "/@northsea/episodes/river"), ("dashboard", "/cp-admin")]:
            visit(path)
            capture(name)
        visit("/cp-admin/my-account/change-password")
        page.locator('input[name="password"]').fill(password)
        page.locator('input[name="new_password"]').fill(changed)
        page.locator('form button[type="submit"]').first.click()
        page.wait_for_load_state("domcontentloaded")
    else:
        visit(admin + "/episodes")
        assert episodes[-1][0] in page.locator("body").inner_text()

    anonymous = pw.request.new_context(base_url=origin)
    rss = anonymous.get("/@northsea/feed.xml")
    assert rss.status == 200
    channel = ElementTree.fromstring(rss.body()).find("channel")
    assert channel.findtext("title") == show
    assert {item.findtext("title") for item in channel.findall("item")} == {e[0] for e in episodes}
    media = channel.find("item/enclosure").attrib["url"]
    assert media.startswith(origin + "/"), "Incorrect media URL"
    audio = anonymous.get(media, headers={"Range": "bytes=0-63"})
    assert audio.status == 206 and len(audio.body()) == 64, audio.status
    browser.close()
    print("Verified anonymous RSS and audio seeking", sys.argv[2])

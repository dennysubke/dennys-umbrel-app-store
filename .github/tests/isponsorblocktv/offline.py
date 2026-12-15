"""Run inside the upstream image with --network none. Only loopback is used."""
import asyncio
import json
from hashlib import sha256

from aiohttp import web
from aiohttp.test_utils import TestServer, TestClient
from iSponsorBlockTV import api_helpers
from iSponsorBlockTV.helpers import Config
from iSponsorBlockTV.constants import skip_categories
import dashboard

HEADERS = {"X-TV-Dashboard": "1"}


async def test():
    assert not dashboard.CONFIG.exists(), "Use a fresh disposable data directory"
    requests = []

    async def pair(request):
        code = (await request.post())["pairing_code"]
        requests.append(code)
        if code.startswith("9"):
            return web.Response(status=400)
        return web.json_response({"screen": {"screenId": "screen-fixture-" + code[0] * 30,
                                              "loungeToken": "discard-me", "name": "TV"}})

    async def segments(request):
        assert request.match_info["prefix"] == sha256(b"local-video").hexdigest()[:4]
        assert set(request.query.getall("category")) == {"intro", "sponsor"}
        return web.json_response([{"videoID": "local-video", "segments": [
            {"segment": [0, 1], "UUID": "short", "locked": 1},
            {"segment": [25, 45], "UUID": "long", "locked": 1}]}])

    mock = web.Application()
    mock.router.add_post("/pairing/get_screen", pair)
    mock.router.add_get("/skipSegments/{prefix}", segments)
    async with TestServer(mock) as upstream:
        api_helpers.api_base = str(upstream.make_url("")).rstrip("/")
        async with TestClient(TestServer(dashboard.application())) as client:
            state = await (await client.get("/api/state")).json()
            assert state["service"] == "idle" and not state["devices"]
            assert (await client.post("/api/change", json={})).status == 403
            assert (await client.post("/api/change", json={}, headers={
                **HEADERS, "Sec-Fetch-Site": "cross-site"})).status == 403
            assert (await client.get("/data/config.json")).status == 404
            assert (await client.get("/dashboard.py")).status == 404

            async def change(action, status=200, **values):
                nonlocal state
                reply = await client.post("/api/change", headers=HEADERS, json={
                    "action": action, "revision": state["revision"], **values})
                text = await reply.text()
                assert status == reply.status, (text, reply.status)
                assert not any(word in text for word in ("screen-fixture", "discard-me", "test-key", "screen_id"))
                if status == 200:
                    state = json.loads(text)

            await change("pair", 400, name="Test", code="123")
            assert not requests
            await change("pair", 400, name="Test", code="999 000 111 222")
            assert requests == ["999000111222"]
            await asyncio.sleep(3.1)
            await change("pair", name="Living room", code="123-456 789 012")
            assert requests[-1] == "123456789012"
            assert state["devices"] == [{"name": "Living room", "offset": 0}]
            assert state["service"] == "running"
            await asyncio.sleep(3.1)
            assert (await (await client.get("/api/state")).json())["service"] == "running"
            await change("pair", 400, name="Duplicate", code="123456789012")
            assert requests.count("123456789012") == 2
            await asyncio.sleep(3.1)
            await change("pair", name="Bedroom", code="234567890123")
            assert len(state["devices"]) == 2
            await change("edit", 400, index=0, offset=6000, name="Office")
            await change("edit", index=0, offset=-150, name="Office")
            await change("unlink", 409, revision="stale", index=0)
            await change("unlink", 400, index=-1)
            await change("rules", 400, skip_categories=["invalid"], minimum_skip_length=1)
            await change("rules", skip_categories=[c for _, c in skip_categories], minimum_skip_length=0)
            await change("rules", skip_categories=[], minimum_skip_length=1)
            await change("rules", skip_categories=["intro", "sponsor"], minimum_skip_length=2)
            await change("channel", 400, name="Test", id="UC" + "0" * 22, key="")
            await change("channel", name="Test", id="UC" + "0" * 22, key="test-key-" + "0" * 30)
            assert state["has_key"]
            await change("remove-channel", index=0)
            assert not state["has_key"]
            cfg = Config(str(dashboard.DATA))
            cfg.validate()
            assert cfg.devices[0].name == "Office" and cfg.devices[0].offset == -0.15
            assert cfg.apikey == "" and not cfg.channel_whitelist
            assert not any(v in dashboard.CONFIG.read_text() for v in ("123456789012", "discard-me", "test-key"))
            assert dashboard.CONFIG.stat().st_mode & 0o777 == 0o600
            cfg.sponsorblock_api_url = api_helpers.api_base + "/"
            async with api_helpers.ClientSession() as session:
                result = await api_helpers.ApiHelper(cfg, session).get_segments("local-video")
                assert result == [{"start": 25, "end": 45, "UUID": ["long"]}], result

        async with TestClient(TestServer(dashboard.application())) as client:
            state = await (await client.get("/api/state")).json()
            assert len(state["devices"]) == 2 and state["service"] == "running"
            await change("unlink", index=1)
            await change("unlink", index=0)
            assert state["service"] == "idle" and not state["devices"]
    print("Passed local YouTube pairing, client lifecycle, SponsorBlock lookup, timing and privacy tests.")


asyncio.run(test())

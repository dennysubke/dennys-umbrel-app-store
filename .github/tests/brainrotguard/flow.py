"""Run inside the stock image using temporary data and mocked external APIs."""
import asyncio
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from starlette.testclient import TestClient

from umbrel_setup import start
from config import load_config
from main import BrainRotGuard, fastapi_app
from data.video_store import VideoStore


def hidden(response, name):
    assert response.status_code == 200
    return re.search(f'name="{name}" value="([^"]+)"', response.text)[1]


with tempfile.TemporaryDirectory() as work:
    directory = Path(work)
    password = secrets.token_hex(18)
    token = "123456789:" + secrets.token_hex(18)
    base = "https://umbrel.local:28386"
    os.environ.update(BRG_DB_PATH=str(directory / "videos.db"), BRG_LOCALE="en",
                      BRG_BASE_URL=base, BRG_PAIRING="Normal", SETUP_PASSWORD=password)
    setup = start.setup_app(directory, password, base, False)
    setup.state.server = SimpleNamespace(should_exit=False)
    browser = TestClient(setup, base_url=base)
    code = hidden(browser.get("/"), "code")
    form = {"code": code, "token": token, "pin": "0516", "password": password}
    headers = {"origin": base}
    assert browser.post("/", data=form).status_code == 403
    assert "Check the setup password" in browser.post("/", data=dict(form, password="wrong"), headers=headers).text
    saved = directory / "telegram.json"
    assert not saved.exists()
    message = {"chat": {"type": "group", "id": 789}, "text": code, "from": {"id": 789}}
    def telegram(*args, **kwargs):
        return httpx.Response(200, json={"result": [{"message": message}]},
                              request=httpx.Request("POST", "https://example.invalid"))
    with patch.object(httpx.AsyncClient, "post", side_effect=telegram):
        assert "No match" in browser.post("/", data=form, headers=headers).text
        assert not saved.exists()
        message["chat"]["type"] = "private"
        result = browser.post("/", data=form, headers=headers)
        assert "Telegram connected" in result.text and token not in result.text and password not in result.text
    assert setup.state.server.should_exit
    assert saved.stat().st_mode & 0o777 == 0o600
    assert json.loads(saved.read_text()) == {"chat": "789", "token": token}
    with patch.object(os, "execv") as launch:
        start.main()
        assert launch.call_args.args[1][-1] == "main.py"
    assert "SETUP_PASSWORD" not in os.environ
    config = load_config()
    assert config.telegram.admin_chat_id == "789" and config.telegram.bot_token == token
    brg = BrainRotGuard(config)
    asyncio.run(brg.setup())
    viewer = TestClient(fastapi_app, base_url=base)
    login = viewer.get("/")
    assert login.url.path == "/login"
    result = viewer.post("/login", data={"pin": "0516", "profile_id": "default",
                                         "csrf_token": hidden(login, "csrf_token")})
    assert result.url.path == "/" and result.status_code == 200
    print("Pairing, permissions, credential reload and PIN login passed")

    fixture = {"video_id": "brg12345678", "title": "Clouds", "channel_name": "Science",
               "duration": 120, "thumbnail_url": "https://i.ytimg.com/vi/brg12345678/hqdefault.jpg"}
    state = fastapi_app.state
    state.extractor = SimpleNamespace(search=AsyncMock(return_value=[fixture]),
                                     extract_metadata=AsyncMock(return_value=fixture))
    state.notify_callback = AsyncMock()
    search = viewer.get("/search?q=clouds")
    vid = fixture["video_id"]
    request = viewer.post("/request", data={"video_id": vid, "csrf_token": hidden(search, "csrf_token")})
    assert request.url.path == "/pending/" + vid
    state.notify_callback.assert_awaited_once()
    assert viewer.get("/watch/" + vid, follow_redirects=False).status_code == 303
    asyncio.run(brg.bot._cb_video_action(AsyncMock(), "approve_edu", "default", vid))
    assert viewer.get("/api/status/" + vid).json()["status"] == "approved"
    assert "youtube-nocookie.com" in viewer.get("/watch/" + vid).text
    asyncio.run(brg.bot._cb_video_action(AsyncMock(), "revoke", "default", vid))
    assert viewer.get("/api/status/" + vid).json()["status"] == "denied"
    brg.video_store.close()
    start.pair(directory, token, "456", "")
    db = VideoStore(str(directory / "videos.db"))
    assert db.get_profile("default")["pin"] == "0516" and db.get_video(vid)["status"] == "denied"
    db.close()
    print("Request, approval, playback page, revocation and reconnection passed")

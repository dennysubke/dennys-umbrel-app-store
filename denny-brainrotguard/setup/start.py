"""Pair a private Telegram chat on first use, then run the upstream application."""
import asyncio
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile

import httpx
import uvicorn
from jinja2 import Environment, FileSystemLoader
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, PlainTextResponse
from starlette.routing import Route

from data.video_store import VideoStore

PAGE = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=True).get_template("setup.html")
SECURITY = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}
COOKIE = "__Host-brg-setup"


async def private_chat(token, code):
    # Read a dedicated bot's queue without acknowledging updates. The upstream
    # bot clears its queue when it starts polling. Never log the request URL.
    try:
        async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
            response = await client.post(
                f"https://api.telegram.org/bot{token}/getUpdates",
                json={"timeout": 0, "allowed_updates": ["message", "callback_query"]},
            )
            response.raise_for_status()
            updates = response.json()["result"]
    except (httpx.HTTPError, ValueError, KeyError):
        return None
    for item in reversed(updates):
        message = item.get("message", {})
        chat = message.get("chat", {})
        sender = message.get("from", {})
        if (chat.get("type") == "private" and chat.get("id") == sender.get("id")
                and isinstance(chat.get("id"), int) and chat["id"] > 0
                and not sender.get("is_bot") and message.get("text", "").strip() == code):
            return str(chat["id"])
    return None


def pair(directory, token, chat, pin):
    # Reconnecting the bot must never change existing profiles or PINs.
    store = VideoStore(str(directory / "videos.db"))
    try:
        if not store.get_profiles():
            if not re.fullmatch(r"[0-9]{4,8}", pin):
                raise ValueError("Choose a 4 to 8 digit PIN for the first profile.")
            if not store.create_profile("default", "Default", pin=pin, icon="🌱", color="#ffd3ad"):
                raise RuntimeError("Could not create the first profile")
    finally:
        store.close()
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
        json.dump({"token": token, "chat": chat}, out)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, directory / "telegram.json")


def setup_app(directory, password, origin, reconnect):
    lock = asyncio.Lock()

    def screen(code, error="", done=False):
        html = PAGE.render(code=code, error=error, done=done, origin=origin,
                           first=not (directory / "telegram.json").exists(), reconnect=reconnect)
        page = HTMLResponse(html, headers=SECURITY)
        if done:
            page.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict")
        else:
            page.set_cookie(COOKIE, code, max_age=600, secure=True, httponly=True, samesite="strict")
        return page

    async def index(request: Request):
        if request.method == "GET":
            return screen("BRG-" + secrets.token_hex(6).upper())
        if request.headers.get("origin") != origin:
            return PlainTextResponse(f"Open {origin} in your browser and try again.", 403, headers=SECURITY)
        if (request.headers.get("content-type") != "application/x-www-form-urlencoded"
                or not request.headers.get("content-length", "").isdigit()
                or int(request.headers["content-length"]) > 4096):
            return PlainTextResponse("Invalid form", 400, headers=SECURITY)
        form = await request.form()
        code = form.get("code", "")
        if not re.fullmatch(r"BRG-[A-F0-9]{12}", code) or code != request.cookies.get(COOKIE):
            return screen("BRG-" + secrets.token_hex(6).upper(), "Your code expired. Send the new code to your bot.")
        if not secrets.compare_digest(form.get("password", "").encode(), password.encode()):
            await asyncio.sleep(1)
            return screen(code, "Check the setup password under Default credentials in Umbrel.")
        token = form.get("token", "").strip()
        if not re.fullmatch(r"[0-9]{5,16}:[A-Za-z0-9_-]{30,80}", token):
            return screen(code, "Paste the complete token from @BotFather.")
        async with lock:
            if app.state.paired:
                return screen("", done=True)
            chat = await private_chat(token, code)
            if not chat:
                return screen(code, "No match yet. Check the token and send the code in a private chat with your new bot. Then try again.")
            try:
                pair(directory, token, chat, form.get("pin", ""))
            except ValueError as exc:
                return screen(code, str(exc))
            app.state.paired = True
            app.state.server.should_exit = True
            return screen("", done=True)

    async def icon(request):
        return FileResponse("web/static/brg-icon-512.png")

    app = Starlette(routes=[Route("/", index, methods=["GET", "POST"]), Route("/icon.png", icon)])
    app.state.paired = False
    return app


def main():
    os.umask(0o077)
    directory = Path(os.environ["BRG_DB_PATH"]).parent
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory.chmod(0o700)
    credentials = directory / "telegram.json"
    password = os.environ.pop("SETUP_PASSWORD")
    reconnect = os.environ.get("BRG_PAIRING") == "Reconnect"
    if not credentials.exists() or reconnect:
        app = setup_app(directory, password, os.environ["BRG_BASE_URL"], reconnect)
        server = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=8080, access_log=False))
        app.state.server = server
        server.run()
        if not app.state.paired:
            return
    saved = json.loads(credentials.read_text())
    os.environ.update(BRG_BOT_TOKEN=saved["token"], BRG_ADMIN_CHAT_ID=saved["chat"])
    os.execv(sys.executable, [sys.executable, "-B", "main.py"])


if __name__ == "__main__":
    main()

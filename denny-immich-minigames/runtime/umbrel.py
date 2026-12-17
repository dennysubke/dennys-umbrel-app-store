"""Adapt Immich Minigames 1.2.1 to the local Immich v3 service on Umbrel."""
import asyncio
import os
import time
from uuid import UUID

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from api.deps import get_immich_service
from config import get_settings
from main import app
from persistence.base import get_session_factory
from persistence.immich_db import get_immich_engine
from persistence.immich_tables import asset, person
from persistence.users import UserModel
from services.auth_service import AuthService
from services.immich import ImmichService

settings = get_settings()
settings.immich_api_key = settings.immich_api_key.strip()
# The login page never accepts an unclaimed first registration. Let upstream
# promote the account on startup. A changed password survives future starts.
with get_session_factory()() as db:
    if db.scalar(select(UserModel.id).limit(1)) is None:
        AuthService(db).register(
            email=settings.admin_email, username="admin", full_name="Player One",
            password=os.environ["FIRST_PASSWORD"], invite_code=settings.initial_invite_token,
        )


class ScopedLibrary(ImmichService):
    """Apply the same scope as the games to requests for individual thumbnails."""

    def check(self, table, identifier):
        with get_immich_engine().connect() as connection:
            if connection.scalar(select(table.c.id).where(table.c.id == identifier)) is None:
                raise HTTPException(404, "Thumbnail unavailable")

    def get_asset_thumbnail(self, asset_id, size="preview"):
        self.check(asset, asset_id)
        return super().get_asset_thumbnail(asset_id, size)

    def get_person_thumbnail(self, person_id):
        self.check(person, person_id)
        return super().get_person_thumbnail(person_id)


library = ScopedLibrary()
app.dependency_overrides[get_immich_service] = lambda: library


def bind_library(owner):
    # All writable data is on the Minigames cluster. Retain the original
    # owner across key rotation, so players cannot inherit another library.
    with get_immich_engine().begin() as connection:
        connection.execute(text("INSERT INTO library(owner_id) VALUES (:id) ON CONFLICT DO NOTHING"), {"id": owner})
        if connection.scalar(text("SELECT owner_id FROM library")) != owner:
            return False
        connection.execute(text("SELECT id FROM asset LIMIT 1"))
    return True


lock = asyncio.Lock()
next_check = 0
problem = ""
required = {"user.read", "asset.view", "person.read"}


async def check_key():
    if not settings.immich_api_key:
        return "Add an Immich API key to start playing."
    try:
        async with httpx.AsyncClient(
            base_url=settings.immich_server_url, timeout=5, trust_env=False,
            headers={"x-api-key": settings.immich_api_key},
        ) as client:
            info = (await client.get("/api/api-keys/me")).raise_for_status().json()
            if set(info["permissions"]) != required:
                return "Create a dedicated key with exactly the three permissions below."
            user = (await client.get("/api/users/me")).raise_for_status().json()
            if not await run_in_threadpool(bind_library, UUID(user["id"])):
                return "Use a key from the original Immich account associated with your games."
    except (httpx.HTTPStatusError, ValueError, KeyError, TypeError):
        return "Check your key and permissions in Immich."
    except (httpx.RequestError, SQLAlchemyError):
        return "Check that the official Immich app is running and up to date, then reload this page."
    return ""


@app.middleware("http")
async def require_library(request: Request, call_next):
    global next_check, problem
    path = request.url.path
    if path == "/api/v1/health":
        return await call_next(request)
    async with lock:
        if time.monotonic() >= next_check:
            problem = await check_key()
            next_check = time.monotonic() + (5 if problem else 30)
    if path == "/_entry":
        if not problem:
            return Response(headers={"X-Accel-Redirect": "/_game"})
        return HTMLResponse(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Connect Immich · Immich Minigames</title><link rel="stylesheet" href="/setup.css">
<main><img src="/logo.svg" alt="" width="90"><h1>Connect Immich</h1>
<p>{problem}</p>
<ol><li>Open Immich on this Umbrel and go to <b>Account Settings → API Keys</b>.</li>
<li>Create a key with <code>user.read</code>, <code>asset.view</code> and <code>person.read</code>.</li>
<li>Open <b>Immich Minigames → Settings</b> on Umbrel. Paste the key into <code>IMMICH_API_KEY</code> and save.</li>
<li>Reopen the app and use the login shown under <b>Default credentials</b> in Umbrel.</li></ol>
<p>All invited players share the same library. Only invite people you trust with your photos and location data.</p>
<a href="/">Check connection</a></main></html>""", headers={"Cache-Control": "no-store"})
    if problem:
        return JSONResponse({"detail": problem}, status_code=503)
    response = await call_next(request)
    if path.endswith("/thumbnail"):
        response.headers["Cache-Control"] = "private, no-store"
    return response

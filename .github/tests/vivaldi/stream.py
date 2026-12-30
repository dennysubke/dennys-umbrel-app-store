"""Verify Umbrel login and the Vivaldi desktop stream on a fresh CI host."""
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright


def main():
    domain = sys.argv[1]
    if os.getenv("GITHUB_ACTIONS") != "true" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.local", domain):
        raise SystemExit(2)
    password = sys.stdin.readline().strip()
    base = f"https://{domain}"
    origin = f"{base}:8492"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server"])
        ctx = browser.new_context(base_url=origin, locale="en-US")
        api = ctx.request
        redirect = api.get("/", max_redirects=0)
        assert redirect.status in (301, 302, 303, 307, 308) and "/app-auth" in redirect.headers["location"]
        assert api.post(base + "/trpc/user.login", data={"password": password}, headers={"Origin": base}).ok
        page = ctx.new_page()
        page.set_default_timeout(45000)
        page.goto("/", wait_until="domcontentloaded")
        if "/app-auth" in page.url:
            page.locator('input[type="password"]').fill(password)
            page.get_by_role("button", name=re.compile("^Open ")).click()
        page.wait_for_url(origin + "/**")
        assert page.evaluate("window.isSecureContext && location.origin") == origin
        packets = []

        def observe(socket):
            if socket.url.startswith("wss://") and "/api/websockets" in socket.url:
                socket.on("framereceived", lambda f: packets.append(len(f)) if isinstance(f, bytes) else None)

        page.on("websocket", observe)
        page.goto("/?socket_worker=false", wait_until="domcontentloaded")
        deadline = time.monotonic() + 60
        while sum(packets) < 16000 and time.monotonic() < deadline:
            page.wait_for_timeout(500)
        assert sum(packets) >= 16000, "No authenticated desktop stream"
        print("Received", sum(packets), "bytes from the desktop over WSS")
        browser.close()


if __name__ == "__main__":
    main()

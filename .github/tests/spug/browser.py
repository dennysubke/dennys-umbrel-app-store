"""Use the Umbrel HTTPS proxy and Spug's own login. No external servers are contacted."""
from pathlib import Path
import secrets
import sys
from playwright.sync_api import expect, sync_playwright

domain, stage, fixture = sys.argv[1:]
origin = f"https://{domain}:18288"
dashboard = f"https://{domain}"
owner_password, initial = sys.stdin.read().splitlines()
changed = Path(fixture) / "changed"
first = stage == "install"
if first:
    changed.write_text("Ab2" + secrets.token_hex(18))
password = initial if first else changed.read_text()
endpoint = "/api/config/environment/"


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/api/account/login/", endpoint):
        assert api.get(path, max_redirects=0).status == 302, path
    assert api.post(dashboard + "/trpc/user.login", data={"password": owner_password},
                    headers={"Origin": dashboard}).ok
    assert api.get(endpoint).status == 401
    print("Both Umbrel and Spug require a login")
    page = context.new_page()
    assert page.goto("/").ok
    page.locator("#username").fill("admin")
    page.locator("#password").fill(password)
    with page.expect_response(lambda r: r.url.endswith("/api/account/login/")) as response:
        page.locator("#password").press("Enter")
    result = response.value.json()
    assert not result["error"] and result["data"]["is_supper"]
    if not result["data"]["has_real_ip"]:
        page.locator(".ant-modal-confirm-btns button").last.click()
    page.wait_for_url(origin + "/home")
    expect(page.get_by_text("Workbench", exact=True).first).to_be_visible(timeout=20000)
    print("Verified administrator access through local HTTPS")
    socket_check = page.evaluate("""() => new Promise(resolve => {
        const ws = new WebSocket('wss://' + location.host + '/api/ws/notify/?x-token=' + localStorage.token);
        const done = value => { resolve(value); ws.close(); };
        const timeout = setTimeout(() => done('timeout'), 15000);
        ws.onopen = () => ws.send('ping');
        ws.onmessage = event => {
            clearTimeout(timeout);
            done(event.data === 'pong' ? 'pong' : (event.data.includes('IP') ? 'IP mismatch' : 'unexpected reply'));
        };
    })""")
    assert socket_check == "pong", socket_check
    print("Notification WebSocket answered through the Umbrel proxy")
    headers = {"X-Token": page.evaluate("localStorage.token"), "Origin": origin}
    if first:
        reply = api.post(endpoint, headers=headers, data={"key": "staging", "name": "Staging Lab"})
        assert reply.ok and not reply.json()["error"]
    environments = api.get(endpoint, headers=headers).json()["data"]
    assert any(e["key"] == "staging" and e["name"] == "Staging Lab" for e in environments)
    page.goto("/config/environment")
    expect(page.get_by_text("Staging Lab", exact=True)).to_be_visible(timeout=20000)
    print("Verified the saved environment in the browser after", stage)
    if first:
        reply = api.patch("/api/account/self/", headers=headers,
                          data={"old_password": initial, "new_password": changed.read_text()})
        assert reply.ok and not reply.json()["error"]
        print("Changed the administrator password for the restart test")
    else:
        # Only the throwaway SSH container is enrolled. No runner or user hosts.
        groups = api.get("/api/host/group/", headers=headers).json()["data"]
        result = api.post("/api/host/", headers=headers, data={
            "name": "Lab server", "hostname": "spug-lab", "port": 2222,
            "username": "spugcheck", "pkey": (Path(fixture) / "lab-key").read_text(),
            "group_ids": [groups["treeData"][0]["key"]],
        }).json()
        assert not result["error"] and result["data"]["is_verified"]
        assert "pkey" not in result["data"]
        host_id = result["data"]["id"]
        page.goto("/host")
        expect(page.get_by_text("Lab server", exact=True)).to_be_visible(timeout=20000)
        print("Verified the SSH test host using an ephemeral key")
        sample = secrets.token_hex(16).encode()
        files = "/api/file/object/"
        upload = api.post(files, headers=headers, multipart={
            "id": str(host_id), "path": "/tmp", "token": secrets.token_hex(16),
            "file": {"name": "sample.txt", "mimeType": "text/plain", "buffer": sample},
        })
        assert upload.ok and not upload.json()["error"]
        download = api.get(files, params={"id": host_id, "file": "/tmp/sample.txt"}, headers=headers)
        assert download.ok and download.body() == sample
        print("Verified a file upload and byte-for-byte SFTP download")
        # Read the uploaded, random marker through the same terminal channel as xterm.
        assert page.evaluate(r"""([id, marker]) => new Promise(resolve => {
            const ws = new WebSocket('wss://' + location.host + '/api/ws/ssh/' + id +
                                     '/?x-token=' + localStorage.token);
            let output = '';
            const timeout = setTimeout(() => { ws.close(); resolve(false); }, 20000);
            ws.onopen = () => ws.send(JSON.stringify({data: 'cat /tmp/sample.txt\r'}));
            ws.onmessage = event => {
                output += event.data;
                if (output.includes(marker)) {
                    clearTimeout(timeout);
                    resolve(true);
                    ws.close();
                }
            };
        })""", [host_id, sample.decode()])
        print("Verified the web terminal over WSS and SSH")
    browser.close()

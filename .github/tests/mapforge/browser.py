"""Use the disposable Umbrel's CA, proxy and app password. No tile service or OAuth account required."""
import json
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import urlparse
from playwright.sync_api import expect, sync_playwright

host, phase, folder = sys.argv[1:]
base = "https://" + host
origin = base + ":13043"
fixture = Path(folder)
password = json.loads((fixture / "details.json").read_text())["credentials"]["password"]
assert password and len(password) >= 10
state = fixture / "saved.json"
expect.set_options(timeout=30000)

# Two independent Action Cable clients observe the same map. Send a new
# GeoJSON point through the editor and wait for its broadcast on the peer.
add_pin = """async ([map_id, id, url]) => {
  const identifier = JSON.stringify({channel:'MapChannel', map_id})
  const sockets = []
  function join() {
    return new Promise((resolve, reject) => {
      const sock = new WebSocket('wss://'+location.host+'/cable', ['actioncable-v1-json'])
      sockets.push(sock)
      const timer = setTimeout(()=>reject(Error('Subscription timeout')), 20000)
      sock.onerror = () => reject(Error('WebSocket error'))
      sock.onmessage = ({data}) => {
        const msg = JSON.parse(data)
        if (msg.type === 'welcome') sock.send(JSON.stringify({command:'subscribe', identifier}))
        if (msg.type === 'confirm_subscription') {clearTimeout(timer); resolve(sock)}
        if (msg.type === 'reject_subscription') reject(Error('Subscription rejected'))
      }
    })
  }
  try {
    const [writer, peer] = await Promise.all([join(),join()])
    await new Promise((resolve,reject) => {
      const timer = setTimeout(()=>reject(Error('Marker was not broadcast')), 20000)
      peer.onmessage = ({data}) => {
        const m = JSON.parse(data).message
        if(m?.event === 'update_feature' && m.feature?.id === id) {clearTimeout(timer); resolve()}
      }
      for (const action of [
        {action:'update_map', map_id, name:'Riverside walk'},
        {action:'new_feature', map_id, id, type:'Feature',
         geometry:{type:'Point',coordinates:[8.81,53.08]},
         properties:{title:'Bridge','marker-image-url':url}}
      ]) writer.send(JSON.stringify({command:'message', identifier, data:JSON.stringify(action)}))
    })
  } finally {sockets.forEach(s=>s.close())}
}"""

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale="en-US")
    client = ctx.request
    for path in ("/my", "/login", "/up", "/m"):
        response = client.get(path, max_redirects=0)
        assert response.status in (302, 303, 307, 308, 401, 403), (path, response.status)
    assert client.post(base + "/trpc/user.login", data={"password": sys.stdin.read()},
                       headers={"Origin": base}).ok
    assert client.get("/up").ok
    assert client.head("/mapforge-source.tar.gz").ok
    assert "App-Passwort" in client.get("/login?locale=de").text()
    page = ctx.new_page()
    page.goto("/my", wait_until="domcontentloaded")
    expect(page).to_have_url(re.compile(re.escape(origin) + "/login.*"))
    assert page.evaluate("window.isSecureContext")
    assert page.locator("form[action*='developer']").count() == 0

    def sign_in(value):
        page.locator("#password").fill(value)
        page.locator("form[action='/umbrel/login'] input[type='submit']").click()

    sign_in("incorrect")
    expect(page.locator("form[action='/umbrel/login']")).to_be_visible()
    expect(page.get_by_text("Incorrect app password.", exact=True)).to_be_visible()
    sign_in(password)
    expect(page).to_have_url(origin + "/my")
    expect(page.locator("#maps")).to_be_visible()
    assert client.get("/admin", max_redirects=0).status == 200
    print("Verified HTTPS, Umbrel auth and local owner sign-in")
    if phase == "install":
        headers = {"Origin": origin, "X-CSRF-Token": page.locator('meta[name=csrf-token]').get_attribute("content")}
        created = client.post("/m", headers=headers, max_redirects=0)
        assert created.status in (302, 303), created.status
        location = urlparse(created.headers["location"])
        assert location.netloc == host + ":13043", location.netloc
        key = location.path.split("/")[2]
        assert re.fullmatch("[0-9a-f]{12}", key)
        upload = client.post("/images", headers=headers, multipart={
            "map_id": key,
            "image": {"name": "pin.png", "mimeType": "image/png",
                      "buffer": page.screenshot(clip={"x": 0, "y": 0, "width": 96, "height": 96})}})
        assert upload.status == 200, upload.status
        url = upload.json()["image"]
        marker = secrets.token_hex(12)
        page.evaluate(add_pin, [key, marker, url])
        state.write_text(json.dumps([key, marker, url]))
        print("A second client received the new marker over WSS")
    key, marker, url = json.loads(state.read_text())
    editor = client.get("/m/" + key)
    assert editor.ok and 'id="maplibre-map"' in editor.text().replace("'", '"')
    assert client.get("/m/" + key + ".json").json()["properties"]["name"] == "Riverside walk"
    point = client.get("/m/" + key + ".geojson").json()["features"][0]
    assert point["id"] == marker and point["properties"]["title"] == "Bridge"
    assert point["geometry"]["coordinates"] == [8.81, 53.08]
    image = client.get(url)
    assert image.ok and image.body()[8:12] == b"WEBP"
    assert "Riverside walk" in client.get("/my").text()
    print("Verified owner list, map, GeoJSON and uploaded photo after", phase)
    browser.close()

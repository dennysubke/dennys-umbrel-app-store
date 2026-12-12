"""Exercise the Umbrel HTTPS gateway, Postal API and STARTTLS on a disposable LAN."""
import json
import os
import re
import smtplib
import ssl
import sys
from pathlib import Path

import requests

folder = Path(os.environ["POSTAL_TEST_DIR"])
hostname = os.environ["POSTAL_TEST_HOST"]
origin = f"https://{hostname}:8957"
fresh = sys.argv[1] == "install"
creds = json.loads((folder / "details.json").read_text())["credentials"]
api_key, smtp_key = json.loads((folder / "keys.json").read_text())
client = requests.Session()
client.trust_env = False
client.verify = str(folder / "ca.crt")
login = client.get(origin + "/login", timeout=10)
login.raise_for_status()
token = re.search(r'name="authenticity_token" value="([^"]+)"', login.text)[1]
response = client.post(origin + "/login", headers={"Origin": origin}, data={
    "authenticity_token": token, "email_address": creds["username"],
    "password": creds["password"] if fresh else "Changed-Postal-test-8957!",
}, timeout=15)
response.raise_for_status()
assert "Mail test" in response.text and response.url.startswith(origin + "/")
assert any(c.name == "_postal_session" and c.secure for c in client.cookies)
outgoing = origin + "/org/mail-test/servers/sandbox/messages/outgoing"
if not fresh:
    body = client.get(outgoing, timeout=15).text
    assert "SMTP receipt" in body and "API receipt" in body
    sys.exit(0)

url = origin + "/api/v1/send/message"
assert client.post(url, json={}, timeout=10).json()["status"] == "error"
response = client.post(url, headers={"X-Server-API-Key": api_key}, json={
    "to": ["inbox@recipient.example"], "from": "store@sender.example",
    "subject": "API receipt", "plain_body": "Held in Development",
}, timeout=20)
assert response.json()["status"] == "success"
context = ssl.create_default_context(cafile=str(folder / "local.cert"))
with smtplib.SMTP(hostname, 12525, timeout=15) as smtp:
    smtp.starttls(context=context)
    smtp.ehlo()
    assert smtp.mail("store@sender.example")[0] == 250
    assert smtp.rcpt("inbox@recipient.example")[0] >= 500
    smtp.rset()
    smtp.auth("PLAIN", lambda _=None: "\0mail-test/sandbox\0" + smtp_key)
    smtp.sendmail("store@sender.example", "inbox@recipient.example",
                  "From: store@sender.example\r\nTo: inbox@recipient.example\r\n"
                  "Subject: SMTP receipt\r\n\r\nHeld in Development\r\n")

"""Provision the first Antimatter account while the HTTPS upstream is offline."""
import http.client
import json
import os


def request(path, data=None):
    connection = http.client.HTTPConnection("web", 8065, timeout=30)
    try:
        connection.request("POST" if data else "GET", "/api/v4/" + path,
                           json.dumps(data) if data else None, {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != (201 if data else 200):
            raise SystemExit(f"Antimatter setup failed at {path} (HTTP {response.status})")
        return json.load(response)
    finally:
        connection.close()


def empty():
    config = request("config/client?format=old")
    if config.get("NoAccounts") not in ("true", "false") or config.get("EnableOpenServer") != "false":
        raise SystemExit("Cannot verify Antimatter registration settings")
    return config["NoAccounts"] == "true"


if __name__ == "__main__":
    if empty():
        owner = request("users", {"username": "owner", "email": "owner@antimatter.invalid",
                                  "password": os.environ["INITIAL_PASSWORD"]})
        if "system_admin" not in owner["roles"].split() or empty():
            raise SystemExit("Antimatter did not create its first administrator")
        print("Created the initial Antimatter administrator")
    else:
        print("Existing Antimatter installation, leaving accounts unchanged")

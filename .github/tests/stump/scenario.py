"""Create the server owner and verify library persistence using the Stump API."""
import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    key = fixture / "owner"
    record = fixture / "library"
    new = phase == "install"
    if new:
        key.write_text(secrets.token_hex(18))
        key.chmod(0o600)
    user = {"username": "librarian", "password": key.read_text()}
    page.goto("/")
    expect(page.get_by_test_id("loginOrRegisterButton")).to_be_visible(timeout=45000)
    if new:
        assert api.post("/api/v2/auth/register", data=user).ok
    assert api.post("/api/v2/auth/login", data=user).ok
    assert api.get("/api/v2/auth/me").ok

    def graph(query, variables):
        result = api.post("/api/graphql", data={"query": query, "variables": variables})
        assert result.ok and not result.json().get("errors")
        return result.json()["data"]

    if new:
        result = graph('mutation { createLibrary(input:{name:"Harbour",path:"/data"}) { id name } }', {})
        record.write_text(result["createLibrary"]["id"])
    library = graph("query($id:ID!){ libraryById(id:$id){ id name } }", {"id": record.read_text()})
    assert library["libraryById"] == {"id": record.read_text(), "name": "Harbour"}
    page.goto("/settings/account")
    expect(page.get_by_test_id("loginOrRegisterButton")).to_have_count(0)
    print(f"{phase}: Stump owner and library verified")

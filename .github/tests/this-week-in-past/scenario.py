def verify(page, phase, fixture, version):
    api = page.context.request
    assert version == "4.1.24"
    page.goto("/?SLIDESHOW_INTERVAL=120")
    page.wait_for_function("document.querySelector('#slideshow-image').naturalWidth > 0")
    def resources(path):
        response = api.get("/api/resources/" + path)
        assert response.ok
        return response.json()
    photo = page.locator("#slideshow-image")
    current = photo.get_attribute("src").split("/")[3]
    visible = resources("week")
    assert current in visible
    marker = fixture / "hidden-id"
    if phase == "install":
        assert len(visible) == 2 and not resources("hide")
        page.locator("#pause-zone").click()
        assert page.locator("#pause-zone").inner_text() == "Resume"
        page.locator("#pause-zone").click()
        with page.expect_response(lambda r: r.url.endswith("/api/resources/hide/" + current) and r.request.method == "POST") as response:
            page.locator("#hide-current-image").click()
        assert response.value.ok and current in resources("hide")
        marker.write_text(current)
    else:
        assert phase == "restart" and len(visible) == 1
        hidden = marker.read_text()
        assert hidden in resources("hide") and hidden != current
        assert resources(hidden + "/debug")["name"].endswith(".jpg")

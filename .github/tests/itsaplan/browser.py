"""Check the signed-in UI with sample data on the disposable Umbrel host."""
from datetime import date, timedelta
from http.cookiejar import MozillaCookieJar
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(os.environ["RUNNER_TEMP"]) / "itsaplan"
origin, project = (root / "targets").read_text().splitlines()
jar = MozillaCookieJar(str(root / "session.cookies"))
jar.load(ignore_discard=True, ignore_expires=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-sandbox", "--no-proxy-server"])
    context = browser.new_context(ignore_https_errors=True, locale="en-US", color_scheme="dark",
                                  viewport={"width": 1510, "height": 850}, device_scale_factor=1.6)
    context.add_cookies([dict(name=c.name, value=c.value, url=origin+"/", secure=c.secure) for c in jar])

    def api(path, data=None, method=None):
        response = context.request.fetch(origin + "/api" + path, method=method or ("POST" if data else "GET"),
                                         headers={"Origin": origin}, data=data)
        if not response.ok:
            raise RuntimeError(f"{path} returned {response.status}")
        return response.json()

    account = api("/api/auth/get-session")["user"]
    api("/account/preferences", {"onboardingSeen": True, "theme": "dark"}, "PATCH")
    workspace = next(x["slug"] for x in api("/workspaces") if x["role"] == "owner")
    path = "/" + workspace + "/" + project.replace(".", "/", 1)
    base = "/projects/" + project
    columns = {c["name"]: c["id"] for c in api(base)["columns"]}
    labels = {name: api(base + "/labels", {"name":name, "color":color})["id"] for name, color in [
        ("Design","#a78bfa"),("Mobile","#44baee"),("Research","#2dd4bf"),("Launch","#f4a442"),("Bug","#f07199")]}
    def day(delta):
        return str(date.today() + timedelta(days=delta))

    for column, title, tag, priority, start, duration in [
        ("Backlog","Design a trail elevation chart","Design","medium",4,5),
        ("Backlog","Interview weekend hikers","Research","low",6,4),
        ("Backlog","Add dark mode to route previews","Mobile","high",2,4),
        ("Backlog","Collect field notes from guides","Research","medium",1,3),
        ("Todo","Create a map of water stops","Design","high",0,6),
        ("Todo","Check battery use on long walks","Mobile","medium",3,5),
        ("Todo","Write the beta invitation","Launch","low",5,3),
        ("Todo","Improve the trail search filters","Design","high",1,4),
        ("In Progress","Fix GPS drift under tree cover","Bug","urgent",-2,4),
        ("In Progress","Illustrate the route markers","Design","medium",-4,5),
        ("In Progress","Test the north loop offline","Mobile","high",-1,4),
        ("Done","Publish the trail guide","Launch","medium",-6,5),
        ("Done","Choose a map palette","Design","high",-9,4),
        ("Done","Build the first route preview","Mobile","medium",-10,6),
        ("Done","Review the field survey","Research","low",-8,3),
    ]:
        api(base + "/issues", {"columnId":columns[column],"title":title,"priority":priority,
            "assigneeUserId":account["id"], "labelIds":[labels[tag]],"startDate":day(start),"dueDate":day(start+duration)})

    def view(name, layout, **kwargs):
        return api(base + "/views", {"name":name,"display":{"layout":layout,**kwargs}})["id"]
    board = view("Sprint board", "kanban", group="status",showEmptyGroups=False,
                 properties=["id","priority","assignee","labels","dueDate"])
    timeline = view("Release plan", "timeline", group="status",timelineScale="week",
                    properties=["id","assignee","labels"],showEmptyGroups=False)
    calendar = view("Calendar", "calendar", calendarMode="byWeek", calendarUnscheduledCollapsed=True)
    cards = [
        (0,20,"#FFF9B1","What felt effortless?","The map opened in under a second, even with no signal."),
        (325,0,"#A6D3F5","Next field test","- [x] Download the north loop\n- [ ] Turn off mobile data\n- [ ] Record the walk"),
        (650,25,"#F7C1D9","Lost GPS signal","Can we show the last reliable position in a lighter shade?"),
        (10,260,"#D5F692","A guide’s suggestion","Mark water stops along the trail. They matter most on the ridge."),
        (335,240,"#D0BFFF","Design a new marker","Try a blue drop at two sizes. Check it on a sunny screen."),
        (670,270,"#FFD59E","Ready for the beta?","Invite the hiking club to test both loops this weekend."),
    ]
    nodes = [{"id":str(i),"position":{"x":x,"y":y},"type":"sticker","width":250,"height":186,
              "data":{"title":t,"body":b,"color":c}} for i,(x,y,c,t,b) in enumerate(cards)]
    edges = [dict(id="e"+str(a),source=str(a),target=str(b)) for a,b in [(0,1),(3,4),(1,5)]]
    notes = api(base+"/note-boards", {"name":"Trail test ideas","canvas":{"nodes":nodes,"edges":edges}})["id"]
    page = context.new_page()
    page.set_default_timeout(20000)
    folder = root / "screens"
    folder.mkdir(exist_ok=True)
    for name, route, expected in [("board",f"/view/{board}","Illustrate the route markers"),
                                  ("timeline",f"/view/{timeline}","Illustrate the route markers"),
                                  ("notes",f"/notes/{notes}","last reliable position"),
                                  ("calendar",f"/view/{calendar}","Collect field notes from guides")]:
        # Leave room for all four workflow columns on a desktop.
        page.set_viewport_size({"width": 1760 if name in ("board", "timeline") else 1510,
                                "height": 850})
        page.goto(origin+path+route, wait_until="domcontentloaded")
        # Responsive navigation duplicates some labels in hidden elements.
        # Wait for the actual task or note in the visible document.
        page.wait_for_function("text => document.body.innerText.includes(text)", arg=expected)
        if page.get_by_role("dialog").count():
            page.keyboard.press("Escape")
            page.wait_for_timeout(800)
        page.evaluate("document.fonts.ready")
        # Let the automatic timeline scroll and the notes canvas fit finish.
        page.wait_for_timeout(1500)
        print(f"Rendered {name} on the local HTTPS origin")
        page.screenshot(path=str(folder / (name+".png")))
        assert expected in page.locator("body").inner_text()
    browser.close()

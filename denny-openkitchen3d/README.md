# OpenKitchen3D on Umbrel

Plan a kitchen to scale, compare cabinet finishes and see what each layout costs. Use the floor plan and 3D model side by side or switch to a dimensioned view of a single wall.

## Plan your first kitchen

1. Open OpenKitchen3D from Umbrel, usually at [https://umbrel.local:13032](https://umbrel.local:13032). Trust the local Umbrel HTTPS certificate and sign in with Umbrel. You need no extra account, subscription or API key.
2. Select **Start a new kitchen**. Pick a room shape and enter its inside dimensions. For a metric kitchen with euro estimates, select **Metric** and **Generic Europe**. Alternatively, use **Import scan or JSON** to start with a compatible file from [OpenPlan3D](../denny-openplan3d) or OpenKitchen3D for iOS.
3. Choose a layout and a style. Try **L + island**, then switch between **2D**, **3D**, **Split** and **Elevation**. Use **Open doors** in the 3D view and **Checks** to spot conflicts around doors, windows and walkways.
4. Open **Item list** to review cabinets, appliances, panels and worktops. Download a CSV or use **Print / PDF** for a drawing set. For an image or a 3D model, open **3D** and choose **Export**.

**Prices are planning estimates.** Changing the currency symbol leaves the amounts unchanged. Check measurements on site and confirm prices with a supplier before ordering. The design checks cannot establish compliance with local building rules.

## Back up or move your design

The planner saves projects in **this browser’s IndexedDB**. The device, browser profile and exact address (including scheme, host name and port) determine which projects you see. Umbrel backups do not include these designs. Clearing site data, private browsing and browser storage limits can erase them.

- Choose **Export → OpenKitchen3D project** for an editable JSON backup. Keep the download somewhere safe, for example in Umbrel Files.
- Select the home icon **All kitchens → Import scan or JSON** to restore a file. If that kitchen already exists, the planner opens a separate imported copy.
- Choose **Export → OpenPlan3D JSON** to exchange a plan with other compatible apps. No other Umbrel app is required.
- **Share** puts a copy of the design in the link itself. Anyone with the link has that data. Opening it on this installation also requires network access and a valid Umbrel login. Use a project file to transfer a design between installations.

## Package details

The web app is built from [OpenKitchen3D Cloud 0.1.0 at bb52bec](https://github.com/laanlabs/openkitchen3d-cloud/tree/bb52bece427237b04c334383ec823ff03ca25512). The editor, catalogues and Inter font are served locally. The build excludes Firebase Analytics. Optional links such as the guides and iOS app open external sites. Use a current browser with WebGL 2 and hardware acceleration. Rendering happens on the viewing device.

The Umbrel login proxy is the only entry point. The pinned NGINX image supports Linux AMD64 and ARM64. The server runs as UID 101 on an internal network with a read-only root filesystem, all capabilities dropped and privilege escalation disabled. It verifies the bundled archive before extracting the site into temporary memory. No database or first-run build is needed.

Maintainers can run `bash .github/tests/openkitchen3d/build.sh --check` from the store root on Debian with Node 24, npm, Git, curl and GNU tar. It verifies the source downloads, applies the [Umbrel changes](../.github/tests/openkitchen3d/umbrel.patch), runs the tests and compares the build with the shipped files. Omit `--check` to regenerate the archive and checksum. The templates let umbrelOS replace the static files on updates.

[Upstream documentation](https://github.com/laanlabs/openkitchen3d-cloud#readme) · [MIT license](LICENSE) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

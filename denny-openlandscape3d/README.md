# OpenLandscape3D on Umbrel

Sketch a garden, try different planting layouts and explore the result in 3D. A split view keeps your plan and the 3D model in sync. The editor runs in your browser and uses the graphics hardware of the device you are viewing it on.

## First garden

1. Open OpenLandscape3D on Umbrel, usually at [https://umbrel.local:13031](https://umbrel.local:13031). Trust Umbrel’s local HTTPS certificate and sign in with Umbrel. No additional account or API key is required.
2. Open **Northeast back yard** for an editable example, or use **New site** to set the units, enter dimensions and create your own garden. You can also import an OpenPlan3D JSON file to plant around a building.
3. Select **Draw** to lay out paths and beds. Use **Plants** to add a tree or a hedge. Try October in year ten and adjust **Solar time** to check afternoon shade. Use **Schedules → Bloom calendar** to find gaps in flowering.
4. Choose **Export** for a print sheet, CSV lists, PNG images or a GLB model. For 3D use a current WebGL 2 browser with hardware acceleration. A graphics card on the Umbrel server is unnecessary.

The catalogue and climate defaults cover the Northeast, Southeast and Southwest of the United States. You can work in metres and adjust frost dates. Plant facts are preliminary and the growth models are estimates. Check local guidance before using the suggestions elsewhere.

## Save and move a design

**The browser saves projects in IndexedDB for the exact address you opened.** A different browser, profile, device, host name or port has a separate library. Clearing site data, private browsing and storage eviction can erase work. Umbrel backups do not include these projects.

- For an editable backup, select **Export → OpenLandscape3D project file**. On a small screen use **More**. Keep the downloaded JSON somewhere safe, for example in Umbrel Files.
- To restore it, select **All sites → Import → Choose a .json file…**. If the project already exists, you can replace it or keep both copies.
- To use [OpenPlan3D](../denny-openplan3d), select **Export → OpenPlan3D JSON** and import the file there. Installing OpenPlan3D is optional.
- A **Share** link carries a copy of the design in the URL fragment. Treat it as a private file. Opening the link on this installation also requires network access and a valid Umbrel login. Use a project file for larger gardens or a different installation.

## How it runs

This package serves the [0.1.0 source snapshot](https://github.com/laanlabs/openlandscape3d-cloud/tree/f70ff716d1bf30208046d43d319d2972b2254334) from a pinned NGINX image for Linux AMD64 and ARM64. The app proxy is the only entry point. The web service runs as UID 101 on an internal network with a read-only root filesystem and no Linux capabilities. It verifies the archive checksum and unpacks the static files into temporary memory at startup. There is no server database or first-run npm build.

The [Umbrel changes](../.github/tests/openlandscape3d/umbrel.patch) serve Inter and Fraunces locally, remove Google Analytics and replace the hosted OpenPlan3D upload with file exchange. The editor works offline on your LAN once installed. Optional external links such as the plant guides still open their respective websites.

Maintainers can run `bash .github/tests/openlandscape3d/build.sh --check` from the store root on Debian with Node 24, npm, Git, curl and GNU tar. It verifies the pinned sources, runs the checks and compares all distributed files with a fresh build. Omit `--check` to regenerate the archive and checksum. The Base64 template lets umbrelOS replace the bundle on app updates.

[Upstream documentation](https://github.com/laanlabs/openlandscape3d-cloud#readme) · [MIT license](LICENSE) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

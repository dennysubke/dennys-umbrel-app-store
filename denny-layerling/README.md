# Layerling on Umbrel

A browser-based CAD editor for 3D printing

## Make your first part

1. Open Layerling from the Umbrel dashboard and sign in to Umbrel if prompted. The usual address is `https://umbrel.local:8997`. Trust the local Umbrel certificate on your device. A desktop browser with WebGL 2 works best.
2. Select **Create new 3D design** and give the design a name. Choose **Add shape → Gear** and click the workplane to place it. Try changing the tooth count or center hole diameter.
3. Wait for **Saved on the server** before closing the editor. Open the **Server** tab on a second device to continue working. Avoid editing the same file on two devices at once.
4. Press **Ctrl+E** and choose **Export STL** to download a mesh for your slicer. Choose **3MF** for a multicolor print, **STEP** for another CAD tool or **LYL** to keep an editable Layerling copy. **Save to the server** writes an export beside the design.

## Choose where to save

By default, the server keeps projects and their previews under `data/projects`. Everyone who can open the app can view, change and delete those files. Designs in the **Browser** tab belong to the current browser profile. Move them to the server or export them before clearing site data.

To see exported meshes in **Umbrel Files**, create a dedicated folder there. Select it in **Layerling → Settings → Folder access → Design folder** on Umbrel before starting a project. Layerling can write to the entire selected folder. Changing the folder leaves the previous files in place. Select the original location again to see them.

For a manual backup, stop Layerling and copy its entire `data` directory, including `data/thumbnails` and hidden subfolders. Back up any separate design folder as well. Export browser-only designs separately.

## Editor defaults

In the Umbrel app settings, choose the default theme, enable simple mode for beginners or change the default location for new designs. A browser keeps preferences it has already saved. The **always** option enforces server storage for new designs or keeps the simplified interface active, depending on the setting.

The official AMD64 and ARM64 image runs on an internal network as UID 1000 with a read-only root filesystem. Only the authenticated Umbrel proxy exposes the editor. Remote MCP control is disabled. Geometry runs in the browser, so larger designs benefit from a faster client. This server edition needs a connection to your Umbrel.

[User guide](https://layerling.com/guide/index.html) · [Source and AGPL-3.0 license](https://github.com/henmedia/layerling/tree/v1.201.0) · [Release notes](https://github.com/henmedia/layerling/releases/tag/v1.201.0) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-layerling) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

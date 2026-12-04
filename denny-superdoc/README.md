# SuperDoc on Umbrel

A browser-based Word document editor with tracked changes

Open SuperDoc from your Umbrel dashboard using its HTTPS address on port `8853`. Sign in with your Umbrel account. The app opens a blank document. Choose **Open DOCX** to edit a Word file from your device.

Use the toolbar to format text, insert tables and images, add comments, or switch between Editing, Suggesting and Viewing. Choose **Download DOCX** or press **Ctrl+S** (**Cmd+S** on macOS) to download a copy including comments and tracked changes. Edits stay in the open browser tab until you download them. To continue on another device, transfer the downloaded file and open it there.

The first start fetches the published SuperDoc 2.37.0 browser build, its matching DOCX Engine 0.36.0 and the SuperDoc font pack 0.8.0 from npm. The install hook verifies each archive against a pinned SHA-256 checksum and atomically installs the browser assets in `data/runtime/2.37.0`. Restarts reuse this directory. The web service serves static files behind Umbrel authentication. The browser processes document contents locally, with telemetry disabled.

The integration is distributed under [AGPLv3](https://www.gnu.org/licenses/agpl-3.0.html). The bundled blank document and mark come from the [upstream release](https://github.com/superdoc/docx-editor/tree/v2.37.0). The engine is used as a SuperDoc dependency under its [own license](https://docs.superdoc.dev/resources/docx-engine-license/). The **Source & licenses** link in the editor provides the source links, licenses and font credits.

[SuperDoc documentation](https://docs.superdoc.dev/) · [Community store support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

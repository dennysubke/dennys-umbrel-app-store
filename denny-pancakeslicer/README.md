# PancakeSlicer on Umbrel

A browser slicer for 3D models and layer previews

Use the HTTPS app tile and your Umbrel login. All authorized users share the same workspace. Do not expose the container or forward its port. Use the local Umbrel hostname; additional hostnames are not trusted by default.

Choose **Setup** from the application menu and pick a printer profile and filament. Skip the device connection to work offline. Import a small STL, choose **Slice plate**, and inspect the layer preview. No printer connection or physical print is required. Never send unreviewed output to a printer.

Projects, printer settings, profiles and job files live in `/data`. Stop the app before copying this folder. Treat backups as private. Slicing requires CPU and RAM, and the 3D workspace needs WebGL.

[Corresponding upstream source](https://github.com/ZimengXiong/PancakeSlicer/tree/v0.6.7) and the bundled source archive are provided under AGPL-3.0-only. The unmodified app retains its source download.

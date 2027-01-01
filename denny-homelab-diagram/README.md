# Homelab Diagram on Umbrel

A visual network editor for switch ports, VLANs and virtual machines

Open the editor through Umbrel over HTTPS. Choose **Load example lab**, follow a link on the canvas and open **Inventory** to inspect device addresses. Use **Export image** to select layers and redact private details. Check the result before sharing.

The hosted editor needs no separate account. Autosave uses IndexedDB in the current browser profile and origin, not your Umbrel disk. Use **Save file** to download a `.homelab.json` backup and **Open file** to restore it. Changing addresses, switching browsers or clearing site data can hide or erase local projects.

MCP is not configured. Optional icon downloads may contact external services. The upstream image runs without a shell or a writable project volume.

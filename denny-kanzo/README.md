# Kanzo on Umbrel

A shared task board for you and your coding agents

Open Kanzo from the Umbrel dashboard and sign in to Umbrel if prompted. Choose **New project**, give it a name and a short slug, then choose **New task**. Drag cards between columns or open a card to add a priority, dependency, image or comment. Anyone granted access to this app in Umbrel shares the same board.

## Connect an MCP client

Select **Streamable HTTP** in your client. Copy the HTTPS address from the open board and append `/mcp`, for example `https://umbrel.local:8925/mcp`. Enter the app password shown by Umbrel as the bearer token. If your client asks for a header, use `Authorization` with the value `Bearer <app password>`. The token grants access to every project on this board. For a local Umbrel address, the client must trust your Umbrel certificate authority.

The browser uses the regular Umbrel login. When using a custom domain, point your reverse proxy at the Umbrel app gateway, preserve the original host, enter the domain under **KANZO_EXTRA_HOST** in the app settings, and restart the app.

## Storage and updates

The first install downloads the checksum-verified Kanzo release for your CPU and builds a small container. Umbrel manages subsequent app updates. The SQLite database, image attachments and local board state live under `data/board` on the selected app drive. Stop Kanzo before making a manual filesystem backup of this directory.

[Kanzo user guide and MCP tools](https://github.com/emanuele-em/kanzo/tree/v0.4.3#readme) · [Source and license](https://github.com/emanuele-em/kanzo/tree/v0.4.3)

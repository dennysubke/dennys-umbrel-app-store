# Memtly on Umbrel

A shared event gallery for photos and videos from guests

Open Memtly from the Umbrel dashboard. Use the profile menu to sign in as **admin** with the password under **App settings → Default credentials**. The first launch downloads the tools Memtly uses for video thumbnails. It reuses them on later starts.

## Invite guests

Open **Galleries** in the admin panel and use the open-gallery button for your event. Share the link or print the QR code from that gallery. The initial gallery has a generated access key. Anyone you give the full invitation to can use it in a browser. Guests can upload without a Memtly or Umbrel account. Open **Review** in the admin panel to approve pending uploads, then select **Slideshow** in the gallery’s view menu to show the approved media.

Use the HTTPS address on port **4877**. Guests using the local address must be on the same network and trust the Umbrel certificate on their device. For off-site guests, route a public HTTPS hostname to Memtly, preserve the original host and open the gallery at that public address before sharing the invitation.

## Storage and backups

Memtly keeps its SQLite database and ASP.NET data-protection keys in `data/config`, original media in `data/uploads`, previews in `data/thumbnails` and custom files in `data/custom-resources`. Stop the app before backing up these directories together. Retain the Umbrel recovery material used to derive its app secrets. `data/tools` holds the architecture-specific media tools and `data/temp` holds working files. The app can rebuild both. External error reporting and public account registration start disabled.

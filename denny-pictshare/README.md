# PictShare on Umbrel

A private image and text host with album links

## Private uploads

Open PictShare from the Umbrel dashboard using your trusted HTTPS device name. Drop a PNG, open My Uploads and copy its link. To make a thumbnail, insert `200x200/forcesize/` just before the filename. Select two or more images to create an album. The exact collection is fixed at creation. Links point to the device name and require an authenticated Umbrel browser. They are not public URLs; external upload clients cannot bypass the login.

This setup enables images, plain text, Markdown and albums. In this version the paste form can store Markdown source as plain text even when Markdown is selected. Raw appends a newline. Use Download for a byte-for-byte copy. HTML hosting, SVG, URL shortening, video, audio and Redis caching are disabled. Keep uploads below 32 MB; proxy and image processing limits also apply. Use only trusted content. Photos may include private metadata. The My Uploads index and deletion codes are kept by the browser. Do not share deletion URLs. Clearing that list or switching browsers will not erase server files.

## Recovery

Stop PictShare and back up `data/files` and `data/logs` privately. Restore both directories with ownership and permissions intact while stopped, then test a saved link. This does not restore browser-local deletion controls. Keep the originals separately. Only the two mount roots are assigned to the image’s root account on startup. The image needs the low-port capability for FrankenPHP.

[Upstream source and AGPL-3.0-or-later license](https://github.com/HaschekSolutions/pictshare/tree/v3.10.3).

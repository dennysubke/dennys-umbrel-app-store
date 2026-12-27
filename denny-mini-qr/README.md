# MiniQR on Umbrel

A QR code designer and scanner with batch export

Open MiniQR through Umbrel over HTTPS. In Create, enter text or choose a data template, check the contrast and download a PNG or SVG. Test the result with Scan before printing. If the browser cannot use your camera, upload an image instead.

The web service is stateless. Browser storage remembers styling on the same origin, but the encoded text can reset on reload. Use Save QR Code configuration before leaving the page to keep both the text and the design. Restore it with Load QR Code configuration. Server backups do not include browser data. Treat saved files and codes as sensitive if they contain contact or Wi-Fi details.

Prefer uploaded images for private designs. Remote logo URLs and external fonts can contact third parties. Opening a scanned link contacts its destination.

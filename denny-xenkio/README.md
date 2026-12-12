# Xenkio on Umbrel

A browser toolbox for PDFs, images, video, text and code

## Try a tool

1. Install **Xenkio** from Denny’s Umbrel App Store on umbrelOS 2.0 or later. Open it from the dashboard and sign in to Umbrel if prompted.
2. Choose **Merge PDF** and select two or more PDF files. Drag the cards into the order you want and enter an output filename.
3. Choose **Merge PDF** in the settings panel. Your browser downloads the combined file.

Use the HTTPS address from the dashboard. If your browser shows a certificate warning, follow Umbrel’s HTTPS setup on that device. PDF merging, camera and microphone access and the service worker need a secure browser context.

## Where your files go

Umbrel serves the web app. Your phone or computer handles file processing, so its available memory limits the size of the files you can work with. Save the results before closing the tab. Browser storage and downloaded files are outside Umbrel’s app backups.

The PDF merger and image compressor work locally. Other tools can contact external services. For example, background removal downloads a model and DNS lookup sends the domain to Cloudflare. Depending on your browser, speech recognition may send audio to the browser vendor. Check the [network access list for this version](https://github.com/irham3/xenkio/blob/v1.1.0/README.md#what-uses-the-network) before entering sensitive information.

## Package details

The authenticated Umbrel proxy serves HTTPS on port 8938. One read-only container runs the [official Xenkio 1.1.0 image](https://github.com/irham3/xenkio/pkgs/container/xenkio) on AMD64 or ARM64. The server needs no database, API keys or access to your Umbrel files. It keeps only temporary runtime files in memory.

[Source and license](https://github.com/irham3/xenkio/tree/v1.1.0) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

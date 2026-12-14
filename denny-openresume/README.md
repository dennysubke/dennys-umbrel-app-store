# OpenResume on Umbrel

A resume builder with live previews and PDF import

## Create a resume

1. Allow a few minutes for installation. Umbrel needs internet access to download the pinned images, source archives and npm packages. It builds the app once on your device.
2. Trust the Umbrel HTTPS certificate on your device and open OpenResume from the dashboard. The usual address is `https://umbrel.local:5101`. Sign in to Umbrel if prompted.
3. Choose **Create Resume**. Select **Create from scratch** or choose a PDF and click **Import and Continue**. An import can replace the existing draft. Download a copy before switching resumes.
4. Edit your details and check the preview. At the bottom of the form, pick the font, color and paper size. The default is US Letter. Select **A4** for a European page size.
5. Click **Download Resume**. Open the PDF and check the page breaks and links before sharing it.

## Check the text in a PDF

Open **Parser** and select an example or browse for your own PDF. Compare the extracted contact details, job titles and dates with the original. This is a preview of one parser. Employers may use different software.

The interface and default headings are in English. You can edit the section headings and type your own text. The parser expects a single column and English headings. Scans need OCR first. Unlock password-protected PDFs before importing them.

## Where the draft lives

OpenResume keeps a single draft in browser local storage. Return to the same address, browser profile and device to continue. Clearing site data, closing a private window or importing another resume can remove it. Umbrel backups do not contain this draft. Keep your original documents and exported PDFs separately. Reimporting a PDF can lose formatting or fields.

Signing out of Umbrel leaves the local draft in the browser. Use separate browser profiles on shared devices. The app has no separate account, server-side document storage or sync service.

## Packaging

The package uses [OpenResume 0.1.0 at 4f8255a](https://github.com/xitanggg/open-resume/tree/4f8255a2c763479837f69f1dccf2a3338730cd79) by Xitang Zhao. This is the version in the upstream package manifest. The same [build recipe](hooks/build/Dockerfile) runs natively on AMD64 and ARM64.

- The build checks both source archives, installs the locked dependencies with lifecycle scripts disabled and generates a static site offline. Only Nginx runs in the final container. It uses a read-only filesystem and a private network behind Umbrel login.
- The package removes the analytics component and the remote star button. It serves fonts, examples and [PDF.js 6.5.438](https://www.npmjs.com/package/pdfjs-dist/v/6.5.438) locally. The import form handles unreadable files and escapes imported bullet text. External links open only when selected.
- Choose **Source** in the app for the corresponding source archive with the modified files, license, lockfile and build recipe. To rebuild the packaged image from the extracted archive, run `docker build -t openresume-local packaging`. For the web files alone, run `npm ci --include=dev --ignore-scripts` and `npm run build` in the extracted directory.

[AGPL-3.0 license](https://github.com/xitanggg/open-resume/blob/4f8255a2c763479837f69f1dccf2a3338730cd79/LICENSE) · [Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-openresume) · [Packaging support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

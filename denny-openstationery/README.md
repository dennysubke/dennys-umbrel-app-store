# Open Stationery on Umbrel

An open-source library of printable calendars, planners and writing paper

1. Open Open Stationery from the Umbrel dashboard and sign in through Umbrel. This package creates no additional accounts.
2. Select a design under Annual, Monthly, Weekly, Photos or Paper. For German labels, open Blueprint 21 and choose Deutsch under Print language. The controls stay in English.
3. Pick your paper and ink. Choose PDF for printing or SVG to continue in a vector editor. Print at actual size and check a single sheet first.

## Local use

The first install downloads a 342 MB archive from GitHub. Allow about 1 GB of free space for extraction. Once ready, the 2027 collection uses about 406 MB. The editor works over your home network without an internet connection. External links, donations and the public activity feed are outside the local service.

Open Stationery processes pictures in your browser. The Save button remembers design settings there. Photos and text entered into exported forms are excluded. Export your shortlist from Saved before changing your browser or clearing site data. Store downloaded documents and photos separately. Umbrel backups skip the replaceable library cache.

## Package details

The package version 2026.12.31 identifies the [source snapshot](https://github.com/peetzweg/openstationery/tree/c141c16fe294ad84e60594c5f8658826bb3784e0). Both services use the same pinned upstream Nginx Alpine image on AMD64 and ARM64. The one-time setup verifies the archive with SHA-256 before extraction and reuses the installed copy on restart. A failed download leaves the prior collection in place. The installer delays the first gallery scroll observer until the editor scripts are ready so the remaining templates also load on slower connections. The read-only web server runs as UID 1000 on an internal network behind the Umbrel app proxy. No host ports, extra permissions or API keys are required.

Keep Require Umbrel login enabled. Access the app over HTTPS from your dashboard or at [umbrel.local](https://umbrel.local:20271/). Use [Copy credit](https://openstationery.com/about/#licensing) in the editor when redistributing a design. See [NOTICE](NOTICE) for the template, brand, font and library credits and [LICENSE](LICENSE) for the code license.

[Upstream project](https://github.com/peetzweg/openstationery) · [Community package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

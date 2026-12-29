# NZBHydra 2 on Umbrel

A single search interface for multiple Usenet indexers

Open Config → Indexers and select a preset or enter your provider details. Test the connection before saving. Use Categories to adjust search groups. If you have a compatible downloader, configure it separately under Downloading. This is a search interface, not a Usenet provider.

All incoming routes require Umbrel authentication, including the API. External clients cannot use the app URL as an anonymous API endpoint. The private `/downloads` directory is stored in app data. Back up `data/config` and `data/downloads` with the app stopped. Protect backups because they may contain provider credentials.

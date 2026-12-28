# Mantium on Umbrel

A manga tracker for following chapters across sites

Open Mantium through Umbrel and choose Add Manga in the sidebar. No separate registration is required. Only share access with people you trust. Search terms and series requests go to external providers.

The dashboard talks to the API over a private app network. The API and database have no host ports. Automatic updates, download integrations and private URL access are off. No external solver or proxy is configured.

Stop Mantium before backing up data/postgres. Restore it with the original permissions and the matching Umbrel secrets. The tracker stores library data and dashboard preferences, not copies of manga chapters.

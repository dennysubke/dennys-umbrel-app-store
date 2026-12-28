# ReadMeABook on Umbrel

An audiobook request manager for Plex and Audiobookshelf

Open the wizard through Umbrel. Choose Audiobookshelf or Plex with Audnexus, then connect a library and configure authentication. Use a unique admin password. Plex, Audiobookshelf, Prowlarr and your download client must be independently reachable by API. Do not disable the Umbrel login. Use dedicated credentials with the least required privileges.

In Umbrel Files, Downloads/ReadMeABook/incoming maps to /downloads and Downloads/ReadMeABook/library maps to /media. Use /media/audiobooks for the library and point the media server to that same folder. Arrange for the download client to place completed jobs in incoming. Keep unrelated files elsewhere. The app can change or remove files in these folders. Use only authorized sources and content.

Allow 90 seconds for shutdown. Stop the app before copying data, including database, Redis and hidden configuration secrets. Back up Downloads/ReadMeABook separately. Restore with original ownership and permissions.

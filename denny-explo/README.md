# Explo on Umbrel

A playlist scheduler for ListenBrainz recommendations

Open Explo through Umbrel. Use admin and the app password from Umbrel. Select a discovery mode, enter your ListenBrainz credentials and choose your media system. The app can modify playlists and contacts the services you configure. Use a dedicated account with minimal permissions and a trusted network. Another app behind browser-only authentication may not accept API requests.

Reserve Music/Explo in Umbrel Files for this app. The container sees only that writable music subfolder at /data. Point your media server at the same files. No third-party downloader folders or cookies are mounted. Use only material you are authorized to copy. Automatic runtime package upgrades are disabled.

Stop Explo before backing up data/config and Music/Explo. Protect the backup: the configuration contains credentials. Restore with original permissions and the same Umbrel secrets.

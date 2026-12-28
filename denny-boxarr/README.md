# Boxarr on Umbrel

A weekly box office tracker for Radarr

Use admin and the password shown by Umbrel. The form login is configured by the package. Connect a Radarr API endpoint accessible from the container. A browser login screen in front of the API prevents this connection. Leave Umbrel authentication enabled.

Choose a region, quality profile and root folder in Radarr. Review the weekly chart manually before enabling automation. Boxarr does not mount your movie folder. Radarr and its clients can still change your library through the API.

Stop Boxarr before copying data/config. Keep configuration, session data and API credentials private and retain the original Umbrel secrets.

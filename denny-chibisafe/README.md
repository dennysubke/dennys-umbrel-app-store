# Chibisafe on Umbrel

A file vault with visual browsing, tags and storage statistics

Open Chibisafe through the local Umbrel HTTPS address and sign in as admin with the app password shown in Umbrel. Change it in your account settings and set the site name under Administration → Settings. Keep registration and anonymous uploads disabled. Do not expose the vault to the internet.

Use the web interface. Share links, integrations and external clients cannot bypass Umbrel authentication. The canonical origin follows the Umbrel hostname. Webhooks can send details about your files to other services; configure them only for trusted destinations.

Stop the app before copying data/database and data/uploads together. Protect both directories, keep their original ownership and restore them as a pair. This package is for a fresh installation, not an in-place migration from version 6.

# Ubooquity on Umbrel

A personal library for reading comics and ebooks in your browser

## First use

Open over HTTPS, sign in through Umbrel and append /admin to the app origin. Set a unique administrator password immediately, before sharing the app. Use that address for subsequent administration. Return to / for the library. Everyone with Umbrel app access can see its shared collection by default. Never forward the internal ports. OPDS clients without an Umbrel session are not supported.

## Add media

Use Files to put permitted CBZ comics in Downloads/Ubooquity/Comics and ebooks in Downloads/Ubooquity/Books. These map to /comics and /books read-only. Restart or scan in administration. Choose a cover for details, download or open the reader. Keep the two port numbers, empty proxy prefix and built-in HTTP settings unchanged. The private library network does not allow external metadata or update requests.

## Backup

Stop the app and back up data/config and the two media directories separately. Restore the configuration with UID and GID 1000 and preserve read access to media. Ubooquity is proprietary software for non-commercial use; commercial use requires contacting the author.

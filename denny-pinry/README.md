# Pinry on Umbrel

A visual pinboard for collecting images and design ideas

Open Pinry through your Umbrel hostname and choose Sign up. Create an account with a username, email and a unique password of up to 32 characters. Sign in, create a board and add pins from local files or public image URLs. Pinry fetches remote images from the source server. Registration is open to people who can access the app through Umbrel; do not share Umbrel credentials. Media URLs are not a separate access control boundary.

This package uses the original Docker image with a read-only Django settings file. The startup command runs migrations without the upstream key-printing bootstrap. Umbrel derives the signing key. Nginx serves the frontend and proxies the API to local Gunicorn workers. No external database, public port or mail delivery is configured.

Stop Pinry and back up data/pinry and your Umbrel secrets before updating. Restore the entire directory while stopped, preserving file ownership. It includes production.db and static/media. Use the matching app version for recovery.

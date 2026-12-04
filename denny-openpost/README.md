# OpenPost on Umbrel

A publishing studio for creating and scheduling social posts

Install OpenPost from Denny’s Community App Store, open it from your dashboard and create an account. The first account becomes the instance administrator. Create a workspace to start drafting posts, editing media and planning your calendar. Additional team members can join by invitation.

## Connect social accounts

Some networks need an HTTPS callback or fetch media from your server. Configure a reverse proxy or tunnel for the entire app on port `3467`, then set `OPENPOST_APP_URL` to that public origin in Umbrel’s app settings. Register the callback address shown by OpenPost with the provider. [Integration guides](https://openpo.st/docs/self-hosting/integrations)

Umbrel login protects the app by default. OpenPost handles provider callbacks, webhook verification and access to media links. If a native client, API integration or collaborator needs direct access, create the administrator account first, then turn off **Require Umbrel login** in the app’s Umbrel settings. OpenPost continues to enforce its own accounts and permissions.

## Back up or move the app

OpenPost runs its own PostgreSQL 17 database and stores media locally. Stop the app before manually copying its entire `data/` directory, then start it again. Include `data/secrets/instance.json` in the backup so encrypted provider credentials and signed sessions survive a restore. [Backup and restore guide](https://openpo.st/docs/self-hosting/maintenance)

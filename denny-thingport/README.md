# Thingport on Umbrel

A personal library for your 3D printing models

Install **Thingport** from Denny’s Community Store and open it from the Umbrel dashboard. Create the first account to become the administrator. You can manage registration and invitations in Thingport’s administration settings. The app ID is `denny-thingport` and its web port is `3846`.

## Add models

Upload files in the browser or open the Umbrel app settings and point **Model import folder** at a dedicated folder in Files. Copy models into that folder. Thingport moves them into its library after import. Choose the destination user and how to group files in **Administration → Storage → Consume Folder**.

The default import folder is `data/consume` inside the app data. Model files live in `data/storage`. PostgreSQL keeps accounts, collections and settings in `data/postgres`. Stop Thingport before making a manual copy of these directories and restore the database and model files together.

## Connect other clients

Use the address shown by Umbrel for your browser and Thingport Grab. If you give the app a custom domain, set **Public URL** under **Administration → Auth** to that full address so generated links work. Configure email under **Administration → Connections → SMTP** to enable email invitations and password resets. Web imports depend on each provider’s access requirements. Local uploads and folder imports work independently.

[Thingport](https://github.com/TautvydasDerzinskas/Thingport) · [Folder import guide](https://github.com/TautvydasDerzinskas/Thingport/blob/thingport-backend-v1.8.0/docs/guides/consume-folder.md)

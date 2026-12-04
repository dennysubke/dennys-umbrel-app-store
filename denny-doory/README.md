# Doory on Umbrel

A design studio for posters, invitations and presentations

Doory by Siam, creator and maintainer of Doory. [Upstream project](https://github.com/shaongitbd/doory) · [Signed upstream license](LICENSE-Doory)

Open **Doory** from the Umbrel dashboard. Choose a starter template or a blank design. Guest drafts stay in the current browser. Sign in to save projects on your Umbrel and work with other people.

- **Administrator** — Sign in with `admin@doory.local` and the app password in Umbrel. The same account can manage users, templates and fonts at `/admin/`. Other people can register their own accounts.
- **Sharing** — In the editor, choose **Share → Share with people**. Pick view, comment or edit access and copy the link. Recipients need to be able to reach the HTTPS address of your Umbrel. Editors sign in with their own Doory account.
- **Content** — The ten templates, shapes and audio library install with the app. A background service downloads the template fonts, additional artwork and the model for removing photo backgrounds. The editor can open while those downloads run. Failed downloads are retried daily.
- **Email and stock photos** — Add an SMTP URL and sender address in the app’s advanced settings for account emails. Unsplash and Pexels keys enable their respective photo libraries.
- **Backups** — Stop Doory and back up the entire `data` directory together with your Umbrel recovery information. PostgreSQL holds accounts, designs and sharing permissions. The `media` and `exports` directories contain uploads, library files and server-generated exports.

[Doory 0.3.1](https://github.com/shaongitbd/doory/releases/tag/v0.3.1) · [Doory self-hosting guide](https://github.com/shaongitbd/doory/tree/v0.3.1/docs/self-hosting)

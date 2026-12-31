# HyCanvas on Umbrel

A design studio for posters, slides and collaborative whiteboards

## First design

Open HyCanvas over HTTPS through Umbrel. Create your own account, then choose a size or a template. Give the design a title, save your work and download a copy. Only trusted users with Umbrel access should register. The editor needs a recent browser and a working WebSocket connection. Share links do not bypass Umbrel login.

## Limits and network

This package does not configure mail delivery, single sign-on, CAPTCHA, external storage or AI keys. Password reset by email requires a mail service. External assets, fonts and optional integrations can contact third parties. Review their privacy terms and costs before use. The project is distributed unmodified; this is an independent community package, not a hosted service.

## Back up and restore

Stop the app before copying both `data/database` and `data/storage` as one protected set. Preserve your Umbrel recovery material for the derived database and signing secrets. Restore both directories with original ownership on the same PostgreSQL major version while stopped. Start the app and open a saved project to verify the restore. Keep separate exported copies of important work.

[Release source](https://github.com/hyscaler/HyCanvas/tree/v0.4.1) · [Self-hosting](https://github.com/hyscaler/HyCanvas/blob/v0.4.1/docs/self-hosting.md)

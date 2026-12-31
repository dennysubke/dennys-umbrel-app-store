# HeyForm on Umbrel

A conversational form builder for private surveys

## Private surveys

Launch HeyForm using your Umbrel HTTPS hostname, not a raw IP. Keep the same address for subsequent visits. Register with a unique password, make a workspace and create a project. Publish a form, open the form link in a browser already signed in to Umbrel and check Submissions. The link does not grant access to Umbrel. Never give out your Umbrel credentials to collect replies.

## Boundaries

Registration stays available behind Umbrel login. Mail verification is disabled because this package has no outbound network access. Email addresses are not proof of identity. Use a password manager: mail recovery, public embeds, external integrations, remote fonts and third-party sign-in are unavailable. Keep uploads modest. MongoDB requires AVX on x86-64 or an appropriate ARMv8.2-A or newer CPU.

## Storage

The web service reaches MongoDB and Valkey on a separate internal network. Neither service publishes ports. Stop the app before copying `data` in its entirety, including uploads and database files. Protect your Umbrel recovery material separately; derived secrets must stay the same on restore. Check that the restored workspace can open a form and export its submissions.

## Credits

[HeyForm Community Edition](https://github.com/heyform/heyform/tree/v3.0.8), AGPL-3.0. Original HeyForm mark from `packages/webapp/src/assets/logo.svg`. Gallery screens use a disposable workspace and fictional hiking suggestions.

# openGym on Umbrel

A workout planner and training log for your home gym

Install openGym from Denny’s Community App Store. On umbrelOS 2, trust your Umbrel’s local HTTPS certificate on each device and open the app from the dashboard. For a device named `umbrel`, the address is `https://umbrel.local:3487`.

Create the first profile with a passkey or password to become the administrator. To require invitations for additional profiles, set `INVITE_ONLY` to `1` in the app’s Umbrel settings after registering. Generate invitations in openGym’s admin dashboard. To connect a mobile app, generate a one-time pairing code in **Settings → Account** in a signed-in browser.

## Use your own domain

Choose the hostname before enrolling passkeys. Point your HTTPS reverse proxy at openGym, then set both `RP_ID` (for example `gym.example.com`) and `ORIGIN` (for example `https://gym.example.com`) in the app’s Umbrel settings. Open openGym at that address on every device. Existing passkeys are tied to the hostname where you registered them. Set a password on your profile before changing domains.

## Backups

Stop openGym before manually copying its entire `data/` folder. It holds profiles, training history, uploaded media and the keys used to sign sessions. Restore the complete folder before restarting the app. Each user can also export their own training data from openGym.

[Upstream self-hosting guide](https://github.com/DuarteSantos8/openGym/blob/v1.4.6/docs/SELF_HOSTING.md) · [Original Umbrel submission by dtrainych](https://github.com/getumbrel/umbrel-apps/pull/6195)

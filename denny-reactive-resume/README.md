# Reactive Resume on Umbrel

Create a resume with a live preview, write a matching cover letter and track applications. This package runs [Reactive Resume 6.1.3](https://github.com/reactive-resume/reactive-resume/releases/tag/v6.1.3) and PostgreSQL 19 on AMD64 and ARM64. Both images are pinned by digest. Allow about 600 MB for the compressed download, plus room for the unpacked images and your data.

## Get started

1. Install **Reactive Resume** from Denny’s Community Store. Keep **Require Umbrel login** enabled. Trust the local Umbrel HTTPS certificate on your device.
2. Launch the app from Umbrel. The usual address is [https://umbrel.local:18518](https://umbrel.local:18518). Use the hostname on your certificate if it differs. The editor and sign-in use this address.
3. Choose **Build your resume** or open [Create account](https://umbrel.local:18518/auth/register). Enter your name, email and a unique password. Registration happens on this Umbrel. Keep the password in a password manager. This installation has no outgoing mail, so verification, email recovery and passkey enrollment are unavailable.
4. Once everyone who needs access has an account, open **Reactive Resume → Settings** in Umbrel and set `FLAG_DISABLE_SIGNUPS` to `true`. Save and allow the app to restart. Existing accounts can still sign in.
5. In **Documents**, create a resume. Use **Write** to enter your experience and **Design** to select a template. Choose **Download PDF** for a copy to send. In **Applications**, add a role, link its resume and cover letter, and set a follow-up date.

## Privacy and connections

The Umbrel login covers the entire site, including uploads, shared pages, API and MCP endpoints. A shared link alone will not let a recruiter in. Send the exported file and keep your Umbrel credentials private. This setup targets a browser on your local network. Clients without an Umbrel session cannot connect independently.

PDF rendering is built in. Some fonts come from external servers and may need internet access the first time you use them. The editor and manual application tracking work without an AI account. Connecting an optional AI or search provider can send prompts, resume content or queries to that service. No provider keys are included.

## Storage and recovery

| App data directory | What to keep |
| --- | --- |
| `data/postgres` | Accounts, resumes, letters, application history and settings |
| `data/uploads` | Uploaded files, including profile photos and attachments |

Stop the app before a manual backup. Copy both directories together with their ownership and permissions, and keep the Umbrel recovery material and app settings safe. Umbrel derives a database password, an authentication secret and a separate key for provider credentials. Changing the secrets can break database access or make saved credentials unreadable.

Restore the same snapshot with the same Umbrel secrets while the app is stopped. Start it, sign in and check a document and an attachment. Use PostgreSQL 19 for this data directory unless you perform a database migration. You can also keep editable copies of individual resumes by downloading JSON alongside your PDFs.

[Self-hosting guide](https://docs.rxresu.me/self-hosting/docker) · [Upstream source and MIT license](https://github.com/reactive-resume/reactive-resume/blob/v6.1.3/LICENSE) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

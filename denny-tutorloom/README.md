# TutorLoom on Umbrel

A teaching platform for building courses and tracking learner progress

Open TutorLoom from the Umbrel dashboard and sign in with **admin@tutorloom.local** and the app password shown by Umbrel. The first launch creates **Umbrel Academy** and **Batch 1**. The account can use the institute portal and the Django administration page at `/admin/`. You can change the initial password in the app. Restarts and updates preserve it.

## Teaching your first course

Open **Courses & Content** to create a course and organize its lessons. Assign it to a batch, then invite trainers and students from **Manage Users**. Each learner gets a personal roadmap, while trainers can review submitted work from their own dashboard.

For email delivery, set your SMTP host, port, account and authorized sender in Umbrel’s advanced app settings. The default transport is STARTTLS on port 587. With SMTP unconfigured, Django writes messages to `data/outbox`, accessible to the server owner. Invitation and reset messages contain private links. Setting `FRONTEND_URL` to your public HTTPS origin lets recipients open links from outside your home network.

## Installation and data

The first installation downloads the pinned v1.0.7 source archive, verifies its SHA-256 and builds the production application for the host CPU. It uses the upstream Python and JavaScript lockfiles. The web portal and API share the HTTPS address opened by Umbrel on port 8924.

PostgreSQL stores accounts, courses, progress and grades in `data/postgres`. Uploaded files are in `data/media` and the background task queue in `data/redis`. Course files open through signed links valid for one hour. Reopen the course or submission to obtain a fresh link. For a manual filesystem backup, stop TutorLoom and copy the entire data directory. Keep the Umbrel seed with your protected recovery materials.

TutorLoom is developed by Pace Wisdom Solutions Pvt. Ltd. The software is distributed under Apache-2.0. Project logos and the original screenshots are credited to Pace Wisdom and retain their upstream trademark terms.

[TutorLoom v1.0.7](https://github.com/pacewisdomhq/TutorLoom/releases/tag/v1.0.7) · [License and trademark terms](https://github.com/pacewisdomhq/TutorLoom/tree/v1.0.7/LICENSES)

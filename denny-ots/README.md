# OTS on Umbrel

A private way to share messages and files that open once

Use your Umbrel HTTPS address in both browsers. Sign in before opening a link. Enter a message, optionally attach a small file, choose an expiry and create the link. Copy the full link including its fragment. Reveal the message only when you are ready to save it.

This installation requires Umbrel login on all routes. It is not a public sharing service. Never share Umbrel credentials. Neither copying the encrypted database nor the server alone replaces a lost link.

Valkey stores unread ciphertext under data/valkey with an append-only log. The expiry ceiling is seven days. Avoid backups of transient secrets. Restoring an old database could make already viewed messages available again. Removal from the app does not guarantee erasure from disks, logs or snapshots.

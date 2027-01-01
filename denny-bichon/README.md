# Bichon on Umbrel

A searchable archive for email and attachments

Open the HTTPS tile and follow the [upstream first-login instructions](https://github.com/rustmailer/bichon/blob/2.5.0/README.md). Sign in as `admin` and replace the public initial password immediately. Do not share access before completing setup. The first login does not grant an archive session until the password has been replaced.

Create a local NoSync account to import mail files, or configure an IMAP account you control. Allow time for indexing before opening the mailbox. Only the authenticated web application is exposed.

Stop Bichon before backing up `/data`. Protect the complete archive and the original Umbrel seed: the encryption password is derived from that seed. Keep independent copies of important mail.

[Corresponding Community source](https://github.com/rustmailer/bichon/tree/2.5.0) · AGPL-3.0.

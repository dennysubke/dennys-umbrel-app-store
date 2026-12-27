# Pønskelisten on Umbrel

A shared wishlist for planning gifts together

Open the app using the local HTTPS address provided by Umbrel. The first start generates a single invitation on an empty database. A local setup service consumes it through the registration API to create the administrator, then exits. It never resets an existing account.

Sign in as admin@example.invalid with the password displayed by Umbrel followed by the three characters Aa7. This suffix ensures the initial password meets the application’s character requirements. Change the password and email address in Account immediately. SMTP is not configured. Create invitation codes from Admin. All participants must already have authorized access through Umbrel; do not share the Umbrel owner password. Public links remain behind Umbrel login.

Create a wishlist, add wishes and assign a group. Enter the local hostname rather than an IP address because the app validates the origin. External product links can contact third parties. Keep the application and its QR or invitation links private.

Stop the app before copying data/files and data/images. The files directory includes SQLite, generated keys and settings. Protect both folders and restore them together, preserving ownership. A restored installation keeps its original users and passwords.

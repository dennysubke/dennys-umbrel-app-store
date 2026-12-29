# VaulTLS on Umbrel

A private certificate manager for mutual TLS authentication

Open VaulTLS through Umbrel over HTTPS. Set up your first administrator with a unique password and choose a name and lifetime for your first certificate authority. Use the same HTTPS hostname when signing in again.

The database is encrypted using a key derived from your Umbrel seed. Back up the entire app data directory securely and retain your Umbrel recovery information separately. Do not copy the database to another device without its original secrets. Keep trace logging disabled.

This package is for interactive use. It does not publish an ACME endpoint or the separate CRL listener. Export the public CA and revocation lists from the administration interface and configure your own relying services separately. Refresh their lists after revocation.

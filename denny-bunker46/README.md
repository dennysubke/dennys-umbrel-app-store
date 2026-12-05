# Bunker46 on Umbrel

A remote signer for your Nostr keys

## Connect a Nostr app

1. Install Bunker46 from Denny’s Community Store. The first install downloads a checksum-verified source archive and builds the web interface and signer on your Umbrel.
2. Open Bunker46 from the Umbrel dashboard at its local HTTPS address. Trust your Umbrel certificate authority on this device and choose **Register** to create your Bunker46 account. Public registration closes after that first account.
3. In **Keys**, choose **Import Key** and enter your nsec. Keep an offline recovery copy. You can try the workflow with a separate test identity first.
4. In **Connections**, choose **Generate bunker:// URI**, select the key, give the client a name and choose its permissions. Paste the URI into a NIP-46-compatible client’s remote-signer login. If the client supplies a `nostrconnect://` URI, choose **Use Nostrconnect URI** instead.

For a shared identity, issue a separate connection for each person or app. For example, grant `sign_event:1` to a client that only needs to publish short text notes. Treat a pairing URI as private. Review activity in the dashboard and revoke individual connections when access should end. Clients communicate through the configured Nostr relays. You can keep the management interface on your LAN.

## Account and recovery

Set up TOTP or a passkey in **Security**. For a passkey, use the same local HTTPS hostname that Umbrel opens each time. The Umbrel login protects the management interface, including first-time account creation.

PostgreSQL stores the encrypted Nostr keys, connections and signing history. The encryption secret is derived from this Umbrel installation’s seed. For recovery, keep an encrypted full Umbrel backup that preserves the database and that seed, as well as a separate offline copy of the nsec. A database-only copy on a freshly initialized Umbrel cannot decrypt the keys.

[Upstream source for this release](https://github.com/dsbaars/bunker46/tree/36a3386b12b306016a07dfc1a44fbeb1e2be0cb1) · [Community store request](https://github.com/dennysubke/dennys-umbrel-app-store/issues/83)

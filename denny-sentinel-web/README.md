# Sentinel Web on Umbrel

A watch-only Bitcoin wallet for Dojo and RoninDojo

1. Install Sentinel Web and trust your Umbrel HTTPS certificate on the device. Leave **Require Umbrel login** on. Enter the separate password shown under the app’s credentials.
2. Open a synced **Dojo** or **RoninDojo**. In RoninDojo choose **Overview → Dojo → Pairing info**. Copy the wallet pairing code or save its QR as a private image. Pair using **Connection**. Use only a trusted Tor v3 Dojo endpoint. Delete saved QR images afterwards.
3. Choose **Add wallet**. Import a single address or an account-level public key. XPUB means BIP44, YPUB BIP49 and ZPUB BIP84. If your wallet exports native SegWit as XPUB, export its corresponding ZPUB before importing. Confirm the displayed address on your signing wallet.
4. **Create PSBT** accepts confirmed account outputs. Use the signing wallet’s master fingerprint, a recipient address, a whole amount in sats and the total fee in sats. Verify the fee and all outputs, including change, independently. Export the unsigned file for your signer. A single address can only be watched.

The app uses the Umbrel Tor proxy and a separate wallet API key. It never needs a node admin key or wallet seed. Your Dojo sees the watched keys and can report incorrect balances. Removing a local watch does not erase the server’s index. Reimporting can reuse unpaid addresses.

The encrypted watch list is stored in `data/wallet/sentinel.v1` and tied to the Umbrel app secret. Back up your Umbrel and retain the original public account exports separately. A list of watched accounts cannot restore funds. This independent project has not undergone a security audit.

[Source, limitations and build instructions](https://github.com/dennysubke/sentinel-web) · [Android inspiration](https://github.com/Sentinel-Watch-OSP/sentinel-android)

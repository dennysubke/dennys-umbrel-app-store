# nexpaper on Umbrel

A searchable filing cabinet for household paperwork

## First filing

Open nexpaper over HTTPS and finish setup immediately. Enter the setup code from the app credentials in Umbrel and choose a unique operator password. Keep the two separate. Enable two-factor authentication in your account and store recovery codes safely. Use Upload to add a test document, open the inbox and check the suggested details before filing it.

## Privacy and backups

Only the authenticated Umbrel proxy reaches this private network. Use a trusted device with access to Umbrel for phone scanning. External update checks, outbound mail, remote identity providers and public upload links are not supported here. No shared host directory is mounted. Vaults manage access inside the application; they do not encrypt the original documents. Stop nexpaper and back up the entire `data/state` directory, including its database and `dokumente`, to encrypted storage. Restore with the app stopped and preserve UID and GID 1000.

## Attribution

[Source and AGPL-3.0 license](https://github.com/DerKezorm/nexpaper/tree/v1.18.3). The gallery uses the upstream frontend logo without its outer tile and the English archive, document and vault screenshots from `docs/screenshots`, cropped and framed with original artwork.

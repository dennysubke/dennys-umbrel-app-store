# NanoClaw on Umbrel

Open the app and sign in as **nanoclaw** using the password in the Umbrel app details. Choose **Console → Set up NanoClaw** and follow the upstream wizard. Supply your own model credentials. Choose the CLI channel to chat in the browser or pair a supported outbound channel such as Telegram. Keep the setup tab open or reopen the console to resume the same terminal session. Once configured, the browser dashboard shows the agent groups, sessions, message activity and logs.

## Requirements

The guest uses 4 GiB RAM and two virtual CPUs. Leave additional memory for umbrelOS and other apps. Its persistent disk grows to a maximum of 48 GiB. Downloading the guest, installing packages and building or pulling an agent image require internet access and several GiB of storage. AMD64 and ARM64 run native guest architectures. The app uses KVM when available and QEMU software emulation otherwise. Expect a longer first start under emulation.

## Access and storage

Only the HTTPS app entry point is published. The console and dashboard require the app password. Docker, provider credentials and agent files live inside the guest. The app only mounts its own storage directory and optionally opens the KVM device. The guest has outbound internet access. Messaging channels that require inbound webhooks need a separate callback or tunnel configured inside the guest. For model sign-in, choose a device-code flow or enter an API key in the wizard.

Stop the app before copying or restoring its virtual disk. Keep the entire app data directory together. Reopening the console after a browser disconnect resumes the existing tmux session. Stopping the app shuts the guest down and ends its interactive terminal session. Registered agents and their saved conversations persist.

The console disables optional upstream setup diagnostics. The dashboard loads its interface from the app.

The machine image is the checksummed Debian 13 generic cloud release. The application checkout starts at upstream v2026.11.0. Local skill modifications live in that checkout. When the console reports a new upstream revision, use the upstream update assistant so it can migrate the database and reconcile installed skills.

The mascot and NanoClaw source come from the upstream project under its [MIT license](https://github.com/nanocoai/nanoclaw/blob/v2026.11.0/LICENSE). The screenshots show the packaged interface with sample agent groups.

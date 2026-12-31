# DOCSight on Umbrel

A signal history and incident log for cable internet

## First visit

Open DOCSight via Umbrel within 15 minutes of starting it. Set a unique administrator password. If the setup window expires, restart the app and open it again. Choose a supported LAN modem and use its address and a dedicated account where available. Do not expose the modem to the Internet. Alternatively, explore the demo before configuring your device. Demo readings are synthetic. Export any notes before leaving demo mode.

## Operation

The web UI requires Umbrel login and HTTPS. The app uses a separate secure session cookie. The modem must be reachable from the container. Raw ICMP and traceroute features requiring NET_RAW are not supported. Leave active probes off. Optional external integrations contact their respective providers. Do not share reports without checking their contents for customer and network details.

Stop DOCSight before backing up the entire data directory, including its private configuration, database and separate backup volume. Keep an encrypted copy off the device. Restore the complete directory with the original permissions and version while stopped. An automatic backup on the same disk does not prevent disk loss.

# BrainRotGuard for Umbrel

Children request YouTube videos from a browser. Parents approve or decline them in a private Telegram chat. The player runs on Umbrel and uses YouTube embeds. You need internet access and a dedicated Telegram bot.

## Pair a parent’s phone

1. On your own device, open BrainRotGuard from Umbrel over HTTPS. Trust your Umbrel’s local certificate. The usual address is [https://umbrel.local:28386](https://umbrel.local:28386). Keep **Require Umbrel login** enabled during setup.
2. In Telegram, open [@BotFather](https://t.me/BotFather), send `/newbot` and follow the prompts. Keep the token private. Use a new bot dedicated to this app so another service cannot consume its updates.
3. Start a private chat with the new bot and send the code shown on the setup page. It expires after ten minutes. The app finds your chat ID from this message. Group messages are ignored.
4. In the setup page, enter the **setup password** from BrainRotGuard’s **Default credentials** in Umbrel and the token from BotFather. Choose a separate 4 to 8 digit PIN for the first child profile. Select **Connect Telegram** and open the player after it starts.
5. Set **BRG_TIMEZONE** in Umbrel’s app settings to your time zone, for example `Europe/Berlin`. The default is UTC. Send `/setup` to your bot and configure profiles, channels and viewing hours. Set limits explicitly if you want a daily cap.

## Set up the child’s device

Use the player URL and the profile PIN. Keep the owner password and your Umbrel session off the child’s device. To use the player independently on a trusted network, first set a unique PIN on **every** profile, then turn off **Require Umbrel login** for this app only. Anyone who can reach the app can then see the login screen. A single profile without a PIN signs in automatically. Keep the player off the public internet.

BrainRotGuard controls playback in its own interface. Restrict other browsers and the YouTube app separately on the child’s device. To allow only previously approved videos and trusted channels, select the profile with `/child` and send `/searchmode off`. Use `/time setup` to schedule viewing hours and set separate limits for learning and entertainment.

## Reconnect or recover access

- If the code does not match, send the current code as a plain message in the private chat with the bot whose token you entered. Check that the bot has no webhook or other service polling it.
- To replace the bot or switch the parent chat, enable **Require Umbrel login**, set **BRG_PAIRING** to **Reconnect** and reopen the app. Pair the new chat and return the setting to **Normal**. This keeps the profiles, PINs and history. Cancel by returning to **Normal** before submitting the form.
- If a token is exposed, revoke it with BotFather and reconnect using the replacement. To change a profile PIN use `/child pin <name> <pin>` in your private chat with the bot.

## Storage and privacy

The official [1.33.0 image](https://github.com/GHJJ123/brainrotguard/releases/tag/v1.33.0) runs as UID 1000 on a separate Docker network. Only Umbrel’s proxy serves the UI. The setup page closes once the bot is paired. The upstream player then takes over on the same port.

Back up the whole `data/db` folder while the app is stopped. It contains SQLite data, including profile PINs, session information, searches, decisions and watch history, plus the private `telegram.json` token and chat ID file. Protect these files and backups like passwords. Search and playback contact YouTube. Telegram processes commands and video requests. The upstream bot also checks GitHub for new releases. YouTube can restrict embedded playback.

[Upstream project](https://github.com/GHJJ123/brainrotguard) · [Telegram commands](https://github.com/GHJJ123/brainrotguard/blob/v1.33.0/docs/telegram-commands.md) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

# Popcorn Vote on Umbrel

[Popcorn Vote 1.5.0](https://github.com/Stadicus/popcorn-vote/releases/tag/v1.5.0) lets a household choose a movie, break ties and keep a shared diary. You play the film separately. This package uses Stadicus’s multi-architecture image for Linux AMD64 and ARM64, pinned by digest.

## Set up your household

1. Get a [TMDB API key](https://www.themoviedb.org/settings/api). Use the API key (v3) in the setup form. An [OMDb key](https://www.omdbapi.com/apikey.aspx) adds IMDb ratings and can be left blank.
2. Open **Popcorn Vote** from the Umbrel dashboard over HTTPS (port `13038`). If prompted, follow Umbrel’s instructions to trust its local certificate on the device.
3. Choose your interface language first. Create a dedicated four-digit family PIN, enter the names of the voters, add your key and check the time zone, weekly vote schedule and movie languages. Finish the wizard before sharing the app. There are no default credentials.
4. To let others use their own devices, open the app icon’s menu on Umbrel and choose **Share with users**. Select the household members who should have access. Each person signs in to Umbrel with their own account, enters the family PIN and selects a voter.

## Run a movie night

- Add suggestions by title. The default allowance is three votes to start and one each week up to five, counting votes already placed. Use **+** and **−** to move votes.
- Open the TV view on a larger screen. On a phone, open **Movie Night**, mark anyone who is away and select **Reveal winner**. The app spins a wheel if the leaders tie.
- Mark the winner as watched and rate it in the archive. You can export the list and the archive as CSV files.

## Privacy and storage

Leave **Require Umbrel login** enabled. A voter profile is a convenience for trusted households. Anyone past both sign-in steps can choose another person and spend their votes. Use a unique PIN and keep the app on your trusted network.

Movie searches, metadata and artwork use TMDB. IMDb lookups use OMDb if configured. The family list, votes and ratings live on your Umbrel. The app runs as UID/GID `1000:1000` behind the Umbrel gateway with no directly published container port. The upstream health check calls `/healthz`.

Back up the entire `data/` directory, including `config.yaml`, `popcornvote.sqlite`, covers and automatic backups. Version 1.5.0 writes the shared PIN and API keys to its private configuration file in plain text. Protect backups accordingly. Stop the app before a manual copy or restore, preserve ownership and file permissions, then start the app again. Automatic database backups on the same disk do not protect against disk loss.

[Upstream manual](https://github.com/Stadicus/popcorn-vote/blob/v1.5.0/DOCUMENTATION.md) · [Upstream Umbrel package](https://github.com/Stadicus/popcorn-vote/tree/ed6121003c716eed095b15c62ea70869c22be75e/packaging/umbrel) · [Packaging issues](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

Popcorn Vote and its icon are by Stadicus under the [MIT license](LICENSE). Film posters shown in the gallery belong to their respective owners. [TMDB attribution](https://github.com/Stadicus/popcorn-vote/blob/v1.5.0/THIRD_PARTY_NOTICES.md) applies. This product uses the TMDB API but is not endorsed or certified by TMDB.

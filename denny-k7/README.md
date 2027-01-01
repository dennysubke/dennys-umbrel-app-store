# K7 on Umbrel

A media server for movies, series and music

Open the HTTPS tile and complete setup immediately. Use the generated Umbrel password as the **setup token** only. Choose your own administrator name and a strong password. Keep the Umbrel login on and guest access off.

Place your own files in `Downloads/K7/movies` and create a movie library pointing to `/media/movies`. Use separate subfolders for music and series. Only `Downloads/K7` is visible and it is mounted read-only. No GPU is passed through. Software transcoding can be CPU intensive. Online metadata providers may receive media titles. Public links, federation and native clients cannot bypass Umbrel authentication.

Stop the app before copying both PostgreSQL and server data. Back up your media separately. Preserve the original Umbrel seed for the derived database and API secrets.

[Corresponding source](https://github.com/kaybi-gh/K7/tree/v1.21.1) · AGPL-3.0.

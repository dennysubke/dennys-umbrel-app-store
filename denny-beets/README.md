# beets on Umbrel

A searchable music catalog with a browser player

Copy a tagged album into `Downloads/beets` and use an authorized Umbrel terminal to run `docker exec -u abc denny-beets_web_1 beet import -A -C -W /music`. This uses existing tags without copying files or writing tags. For individual tracks add `-s`. Repeat for new albums. No automatic import or online lookup is enabled.

Type `artist:Name` or a title in Query and press Enter. Click a result for details or double-click for playback. Back up `data/config` and the separate music folder. Only the web plugin is enabled by default.

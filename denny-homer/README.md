# Homer on Umbrel

[Homer](https://github.com/homer-dashboard/homer) turns a YAML file into a start page for your links. Open it from Umbrel, usually at [umbrel.local:18944](https://umbrel.local:18944). Trust the Umbrel HTTPS certificate on the devices you use. Keep **Require Umbrel login** enabled. Homer has no separate accounts. Everyone with access sees the same dashboard.

## Add your own apps

1. Open **Dashboard files** in the top bar, or open **Files → Home → Homer**. On a phone, open the menu first.
2. Open `config.yml` in a text editor. You can also download the file, edit it and replace it in the same folder. Use spaces for indentation. Save a backup somewhere outside this folder.
3. Add a bookmark to an existing `items` list. Match the indentation of the other entries. Replace the example URL with the address you use for that app.
4. Save the file and reload Homer. Press **/**, type a name, tag or keyword, then press **Enter** to open the first match. Press **Esc** to clear the search.

```yaml
      - name: Music
        subtitle: Browse my albums
        icon: fas fa-music
        url: "https://music.example.org/"
        keywords: audio records
        target: _blank
```

Homer does not discover installed apps automatically. The starter links use your Umbrel’s local hostname at first launch. If you rename the server or access it through another address, update the links in both YAML files.

## Pages and artwork

The **Guide** tab opens `guide.yml`. To add a page, create `media.yml` next to it and add the following item under `links` in `config.yml`. The new page inherits the main settings and can define its own title, groups and colors.

```yaml
  - name: Media
    icon: fas fa-film
    url: "#media"
```

For a local logo, put `album.png` in a folder named `pictures` next to `config.yml` and use `logo: assets/pictures/album.png` in place of the item’s `icon`. Homer reserves `assets/icons/` and `assets/manifest.json` for the bundled app icons and web manifest.

## Storage and privacy

- Use a dedicated folder. Anyone who can open Homer can read its dashboard files, even if a file has no visible link. Keep passwords, API keys and private documents elsewhere. Smart cards call their services from the browser and may require HTTPS and CORS support from those services.
- To use an existing dashboard, select its folder under **Folder access** in Homer’s Umbrel settings. The folder must contain `config.yml` at its top level. Changing this setting does not copy files. Update the shortcut to **Dashboard files** if you move the starter files.
- The web server only reads the selected folder. On startup the package creates the starter files in **Home/Homer** if the main configuration is missing. An existing configuration is left alone. Back up your dashboard folder separately and keep the original until you have checked a restored copy.
- If an edit fails to load, check YAML indentation, quoted colors and quoted links that start with `#`. Restore your previous file and reload the page.

This package uses the upstream [26.12.2 release](https://github.com/homer-dashboard/homer/releases/tag/v26.12.2) and the [multi-platform image](https://hub.docker.com/r/b4bz/homer) pinned by digest for AMD64 and ARM64. Only the Umbrel proxy connects to the private web service on port 8080. No database or Docker socket is required.

[Configuration reference](https://github.com/homer-dashboard/homer/blob/main/docs/configuration.md) · [Smart cards](https://github.com/homer-dashboard/homer/blob/main/docs/customservices.md) · [Report a packaging issue](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

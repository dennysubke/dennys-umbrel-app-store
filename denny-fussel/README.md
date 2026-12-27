# Fussel on Umbrel

A private photo gallery built from your album folders

Use Files to create an album such as Downloads/Fussel/Coast and copy photos into it. The initial gallery is empty. The selected input folder is read-only. Use a dedicated folder of trusted images, without links. Everyone with Umbrel access can see the generated photos, names, dates and camera details. Keep Umbrel login enabled.

Fussel checks for changes every five minutes and rebuilds on startup. Reload the page after generation. Large albums take time and need space for two sets of previews. The previous gallery stays visible until the next successful build, even after you remove a photo. Stop the app before withdrawing sensitive material.

Back up your source folder separately. The private site in data/site contains generated files, not a backup of your originals. Caddy serves only the generated site through the Umbrel proxy. There is no separate gallery account.

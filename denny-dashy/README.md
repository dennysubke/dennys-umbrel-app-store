# Dashy

A personal dashboard for your apps and bookmarks. Open Dashy from Umbrel on port 4444. The package uses the upstream image for AMD64 and ARM64.

## Upgrading from 3.x

**Back up before clicking Update or stopping the app.** The 3.x store package kept server-side files inside its container. Umbrel removes that container during the update.

In Dashy, open **Configuration Options → View / Export Config** and download the YAML. If you have different dashboards saved locally in different browsers, export each one from the browser that displays it. Keep a separate copy of any browser-only custom CSS.

For a complete copy of the server-side dashboard, including extra pages, icons and styles, run these commands in an SSH session on your Umbrel while the old Dashy is running.

```sh
backup=$(mktemp -d "$HOME/dashy-3x.XXXXXXXX")
sudo docker cp denny-dashy_web_1:/app/user-data/. "$backup/" &&
  sudo test -s "$backup/conf.yml" && echo "Dashy backup ready in $backup"
```

Once you see the backup confirmation, update Dashy in Umbrel. To restore the saved files, run the following in the same SSH session after Dashy starts. The files are written as Dashy's runtime user.

```sh
sudo tar -C "$backup" -cf - . | sudo docker exec -i --user 1000:1000 denny-dashy_web_1 tar -C /app/user-data -xmf -
```

If you only have an exported YAML file, copy it to your Umbrel and run this command from the directory containing it. Replace `dashboard.yml` with its filename.

```sh
sudo docker exec -i --user 1000:1000 denny-dashy_web_1 sh -c 'cat > /app/user-data/conf.yml' < dashboard.yml
```

Restart Dashy from Umbrel and check your dashboard. Dashy 4 keeps files saved to disk in the app's persistent `data/user-data` directory.

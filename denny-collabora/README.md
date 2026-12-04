# Collabora Office on Umbrel

An online office suite for editing documents together in Nextcloud

This package runs Collabora Online Development Edition (CODE) for Writer, Calc and Impress. Open and share files from a WOPI storage application such as Nextcloud. The Collabora dashboard opens the server administration console.

## Connect Nextcloud on the same Umbrel

1. Install Collabora Office and the official Nextcloud app. Trust your Umbrel's HTTPS certificate on the device you use to edit files. Open Nextcloud at its local HTTPS address, normally `https://umbrel.local:8081`. Use the actual hostname of your Umbrel.
2. In Nextcloud, enable **Nextcloud Office** (`richdocuments`) under **Apps**. Under **Administration settings → Office**, choose **Use your own server**. Enter `http://denny-collabora-code:9980` and save. This address is for the connection between the two containers. The editor advertises the local HTTPS address to browsers.
3. In **Files**, create or open a document, spreadsheet or presentation. Collaborators use the usual Nextcloud sharing permissions. The **Collabora Office** tile in Umbrel opens the administration console. Its username is `admin`. Umbrel shows its password in the app details.

If Nextcloud reports that Collabora cannot reach the callback address (for example after using Nextcloud through a LAN IP), set the callback to the official Nextcloud container. With Nextcloud Office enabled, run this once in your Umbrel terminal:

```sh
sudo docker exec --user www-data nextcloud_web_1 php occ richdocuments:setup \
  --wopi-url http://denny-collabora-code:9980 --callback-url http://nextcloud_web_1
```

If you already maintain a WOPI request allowlist in Nextcloud, include the Collabora server's address as seen by Nextcloud. The two applications use independent allowlists.

## Use another Nextcloud origin

In Collabora's Umbrel app settings, set `aliasgroup3` to the exact storage origin including its port, for example `https://cloud.example.org:443`. For remote clients, give the editor its own HTTPS hostname, proxy HTTP and WebSocket requests to Collabora, and set `server_name` to that hostname and port, for example `office.example.org:443`. Configure that editor URL in Nextcloud Office. Both servers and the browser need to reach their respective URLs and trust the corresponding certificates.

## Update the preview

Save and close open documents before updating the 24.04 preview. The app ID and port 9980 carry over. Nextcloud already stores the documents, sharing permissions and versions. After updating, use the generated console password shown by Umbrel and recheck the Office connection as described above. Reapply a custom storage origin in the app settings if you used one.

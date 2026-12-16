# Haben on Umbrel

[Haben by Tristan Teufel](https://github.com/Speicherstadt/haben) is a German-language bookkeeping app. This community package uses the unmodified [0.18.0 release](https://github.com/Speicherstadt/haben/releases/tag/v0.18.0) on AMD64 and ARM64. It includes PostgreSQL and an encrypted backup service. No other Umbrel app is required.

## Erste Einrichtung

1. Vertraue auf deinem Gerät dem lokalen HTTPS-Zertifikat von Umbrel. Melde dich auf deinem Umbrel an und öffne Haben über das Dashboard, normalerweise unter `https://umbrel.local:7936`. Verwende den tatsächlichen Namen deines Umbrel. Die Anmeldung und Passkeys hängen von diesem Namen ab.
2. Kopiere das Passwort aus den Standardanmeldedaten der App in Umbrel in das Feld **Einrichtungscode**. Der Hinweis zum Serverprotokoll in Haben gilt für die Standardinstallation des Herstellers. Bei Umbrel steht der Code in den App-Details.
3. Gib deinen Namen und deine E-Mail-Adresse ein. Lege ein eigenes Passwort mit mindestens zwölf Zeichen fest. Wähle **Konto anlegen** und richte einen Passkey ein oder klicke auf **Später**. Prüfe danach deine Firmendaten, die Besteuerungsart und den Kontenrahmen.
4. Sichere die unten genannten Schlüssel getrennt vom Gerät. **Haben ist eine Beta.** Prüfe Auswertungen und Meldungen vor der Abgabe. Erstelle vor jedem Update ein Backup. Datenbankmigrationen lassen sich unter Umständen nicht rückgängig machen.

## ELSTER

Haben übermittelt bei der Installation keine Steuerdaten. Ohne ERiC läuft die Übermittlung nur simuliert. Für die manuelle Abgabe kannst du die Werte aus Haben in Mein ELSTER übernehmen und dort einreichen.

Auf AMD64 kannst du in den erweiterten App-Einstellungen von Umbrel deine eigene fünfstellige `ELSTER_HERSTELLER_ID` hinterlegen. Installiere ERiC bei Bedarf in **Einstellungen → ELSTER → ERiC**. Beachte die Lizenz- und Datenschutzhinweise und richte deine Zertifikatsdatei gemäß der [Anleitung von Haben](https://haben.app/einrichtung-elster.html) ein. Das Paket enthält weder ERiC noch eine Hersteller-ID. Auf ARM64 läuft die Buchhaltung nativ. Die zusätzliche x86-Emulation für ERiC ist im Paket nicht enthalten.

## Access and storage

Umbrel protects every route, including the API. Sign in to Umbrel first, then use your own Haben account. External clients that cannot establish an Umbrel session cannot call the API directly. Use the same HTTPS hostname for setup and daily use. Keep the installation on a trusted network.

Only the gateway serves port 7936. The app uses a read-only root filesystem and runs as UID 1000. PostgreSQL and the backup service share an internal network. The database creates a restricted `haben_app` login for the server. Haben uses the owner login for migrations and clears that connection string before starting the web server.

| Directory under the app data root | Contents |
| --- | --- |
| `postgres` | PostgreSQL cluster |
| `belege` | Uploaded documents and attachments |
| `eric` and `eric-log` | Optional ERiC installation and logs |
| `backups/restic` | Encrypted snapshots of the database and documents |
| `backup-state` | Backup schedule and check results |

## Backups and recovery

The backup service runs daily at 03:15 Berlin time. Change `BACKUP_TIME` in Umbrel’s advanced settings if needed. Every seven days it checks a snapshot in a temporary database. Leave room for a second copy of the database. Review results in **Einstellungen → Prüfung und Betrieb**.

Run a backup and list snapshots from the Umbrel terminal, especially before updating.

```sh
sudo docker exec denny-haben_backup_1 backup.sh
sudo docker exec denny-haben_backup_1 restic snapshots
```

Local snapshots share the same disk as your books. Keep an encrypted copy off the device. Before making a file-level copy, stop Haben through Umbrel and copy the entire data root with permissions intact. Start the app again after copying.

Umbrel derives independent secrets from its installation seed. Preserve the Umbrel recovery information. For recovery on another system, also save the following three values in a password manager. Run the commands privately while the app is running. They display secrets. Never paste the output in a support request.

```sh
sudo docker exec denny-haben_web_1 printenv HABEN_ENCRYPTION_KEY BETTER_AUTH_SECRET
sudo docker exec denny-haben_backup_1 printenv RESTIC_PASSWORD
```

A fresh installation with different keys cannot decrypt the original encrypted fields or snapshots. For a recovery from restic, follow the [upstream recovery guide](https://haben.app/installation-backup.html) on an isolated installation with matching keys and both database roles. The backup service mounts documents read-only. A restore needs a separate recovery container with writable copies of the volumes. Verify the newest invoices, receipts and bank entries before switching over.

[German documentation](https://haben.app/) · [AGPL-3.0 source and notices](https://github.com/Speicherstadt/haben/tree/v0.18.0) · [Community support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)

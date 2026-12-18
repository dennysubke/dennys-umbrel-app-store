# Parenthèse on Umbrel

[Parenthèse](https://parenthese.io/en/) connects relatives in an interactive family tree. Each person has a timeline and a place for photographs, video, audio, documents and notes. You can start with one person or import a GEDCOM file.

## First visit

1. Open Parenthèse from Umbrel. With the default local hostname, the address is [https://umbrel.local:4922](https://umbrel.local:4922). Follow Umbrel’s instructions to trust its local certificate. The first start may take a few minutes while the database is prepared.
2. Create your account with an email address and a unique password. There are no default credentials. Save your password in a password manager. Once the first account exists, public sign-up closes. An invitation from a tree owner still allows a co-manager to join.
3. Create a tree and enter a name, or import your genealogy file. Select a person to add a memory or an event. The demo uses a fictional family and is separate from your saved trees.

## Sharing a tree

Umbrel login protects the whole app, including links to trees. Anyone who follows a link must also be able to reach your Umbrel. A local address works only on your network or over a suitable private connection.

To let relatives visit without your Umbrel credentials, create your account first and set up sharing in Parenthèse. Choose whether to review suggested edits. If everyone who can reach the app may see its login screen, you can switch off **Require Umbrel login** for Parenthèse in the app’s settings. This applies to the whole app. Never send anyone your Umbrel password. For remote access, use a trusted private network or a separately configured HTTPS address.

Treat a sharing link like a password. It can include the access key after the hash sign. Change the tree password to revoke access if you send it to the wrong person. The guest session duration in Umbrel controls newly issued sessions. It does not expire the link itself.

## Data and backups

| Directory | Contents |
| --- | --- |
| `data/postgres` | PostgreSQL 16 with accounts, relationships, annotations, contributions and media references |
| `data/media` | Portraits, photographs, video, audio, documents and other uploads |

Back up the entire app before updates. For a manual copy, stop the app and copy both directories together. Umbrel derives the signing key and database credentials from its device seed. Preserve the matching Umbrel recovery information as well. A GEDCOM export transfers people and relationships. The ZIP export can include media, but neither replaces a full backup.

In Umbrel’s app settings, the default storage limit is 5,120 MB per tree. The default guest session lasts 30 days. Changing these settings restarts the app.

## Connections and licensing

The web server forwards requests to the API on a private app network. Only Umbrel serves the browser port. The database has its own internal network and the application uses a non-superuser role. The API applies migrations automatically. No external account or API key is required. Server-side public records searches are disabled. Using a YouTube link can contact YouTube for the thumbnail and playback. Map views and links to research sites can contact third parties.

This package uses the [1.8.0 release](https://github.com/IliesAllali/parenthese/releases/tag/v1.8.0) by Ilies Allali. The web, API and PostgreSQL images are pinned by multi-platform digest for Linux AMD64 and ARM64. Parenthèse is available for non-commercial use under [PolyForm Noncommercial 1.0.0](https://github.com/IliesAllali/parenthese/blob/v1.8.0/LICENSE). The name and logo belong to Ilies Allali. Gallery images use the [upstream demo and its credited media](https://github.com/IliesAllali/parenthese/blob/v1.8.0/frontend/public/demo/CREDITS.md).

[Gallery](https://github.com/dennysubke/dennys-umbrel-app-gallery/tree/main/denny-parenthese) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues) · [Upstream issues](https://github.com/IliesAllali/parenthese/issues)

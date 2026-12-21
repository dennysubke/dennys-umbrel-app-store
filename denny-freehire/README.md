# Freehire on Umbrel

Search vacancies from employer career pages, review the original posting and track applications. This package builds [Freehire](https://github.com/strelov1/freehire/releases/tag/deploy-20261219-2138) on your device. The version in the store is the date of the upstream deployment.

## Getting started

1. Allow room for the build cache, the database and two copies of the search index. The first installation downloads Go and Node dependencies and compiles both services. A device with 8 GB of memory is recommended. Leave several gigabytes free.
2. Open Freehire from Umbrel over HTTPS. Trust the Umbrel LAN certificate on your device and keep **Require Umbrel login** enabled. Use the same Umbrel hostname when signing in.
3. Give the first import a few minutes. Open **Jobs** and try searching for a skill or filtering by country. Search requests run locally. Opening an employer link takes you to its external site.
4. For saved jobs, CVs and application tracking, register inside Freehire with an email address and a unique password. Registration is open to people who can access the app. Accounts are local and separate from freehire.me. Save your password in a password manager.

The package does not configure outbound email, password resets, OAuth, inbox integrations, paid AI services or automatic applications. Some options for these services may still be visible in the upstream interface. No Gmail account or API key is needed for local search and tracking. This build disables the hosted analytics scripts. Your browser can still request company logos from logo.freehire.me, load external badges and follow links to employer sites.

## Listings

The catalogue starts with ten public Greenhouse boards. Asana, Contentful, Datadog, Elastic, Figma, GitLab, Grafana Labs, HelloFresh, N26 and Stripe supply their own listings. Counts and availability change. This installation does not download the full freehire.me dataset.

The catalogue worker imports the boards on startup, refreshes the job and company indexes in sequence, and updates statistics. Select an interval of 3, 6, 12 or 24 hours in the Umbrel app settings. The default is six hours. An incomplete refresh retries after 30 minutes. The previous index stays available during a normal rebuild. The worker reserves 2 GiB of free space on the app data filesystem before starting a swap.

### Add a Greenhouse employer

Use the identifier in a public job board URL, for example `cloudflare` in `https://job-boards.greenhouse.io/cloudflare`. In the Umbrel host terminal, run the following command once for that employer.

```sh
sudo docker exec denny-freehire_catalog_1 /app/add-board --provider=greenhouse --board=cloudflare --company=Cloudflare --apply
```

The next refresh will pick up the change. To remove the same board and close its jobs, run this command and wait for the next refresh.

```sh
sudo docker exec denny-freehire_catalog_1 /app/add-board --provider=greenhouse --board=cloudflare --retire --apply
```

Check recent import activity with `sudo docker logs --tail 60 denny-freehire_catalog_1`. A successful cycle ends with `Catalogue refreshed`. The built-in scheduler only polls Greenhouse.

## Storage and updates

Only the Umbrel proxy faces the LAN. The web frontend uses an internal Go API. Only the catalogue worker has a dedicated outbound network. PostgreSQL with pgvector holds accounts, job boards and application history. RustFS stores uploads in a private bucket with a separate application identity. Meilisearch holds the local search index. Redis is a disposable cache.

Back up the complete app data directory and the Umbrel installation secrets together. Stop the app before a manual filesystem copy. The `data/postgres`, `data/objects`, `data/search` and `data/catalog` directories belong together. The catalogue marker prevents upgrades from restoring boards you previously retired.

The backend runs upstream's versioned migrations on startup. The source archive, base images, services and both native Typst downloads are pinned by digest. No app images, releases or tags are published from the store repository.

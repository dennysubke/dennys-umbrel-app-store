# Gramps Web on Umbrel

A family history workspace for tracing generations together

## Start your tree

Open Gramps Web via Umbrel, create the owner account and complete the initial tree setup. Keep the owner password safe: outbound mail and password recovery by email are not configured. Add a person, record an event and attach its source. Use the family tree, timeline and search to revisit records. Only give trusted people access and protect living relatives’ information.

## Storage and network

The web service and background worker share one tree and its media. Wait for imports, indexing and exports to finish before stopping the app. Valkey has no host port. Large trees, media and exports need extra RAM and disk space. Telemetry is disabled. Optional maps and remote services may contact outside providers. External sync tools cannot bypass the Umbrel login.

## Back up and restore

Keep regular Gramps exports and separate copies of the media off the device. For complete recovery, stop the app after tasks finish, save the full `data` directory and protect your Umbrel recovery material. Restore the complete set with its original ownership while stopped. Start the app and check people, sources, media and search. A GEDCOM export alone does not preserve the full database or user accounts.

[Web client source](https://github.com/gramps-project/gramps-web/tree/v26.12.1) · [API](https://github.com/gramps-project/gramps-web-api) · [Documentation](https://www.grampsweb.org/)

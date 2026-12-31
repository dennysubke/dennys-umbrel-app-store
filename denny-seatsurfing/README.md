# Seatsurfing on Umbrel

A desk and room booking calendar with interactive floor plans

## First reservation

Open Seatsurfing through Umbrel. Use admin@seatsurfing.local with the generated app password shown by Umbrel, then change it and keep it in a password manager. Choose Sample Floor, a time and an available desk. Confirm it and check My bookings. Replace the sample layout in Administration → Areas. The sample floor plan shown in the gallery is by [Marco Garbelini](https://www.flickr.com/photos/garbelini/300134781), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), as displayed by Seatsurfing with desk overlays and cropped to the gallery frame.

## Access and recovery

Use this as a private booking console, not a public employee portal. Do not share your Umbrel credentials. Server networks are internal; no outbound mail, remote calendars, public links, identity providers or plugins are configured. Session signing keys rotate on restart; sign back in. The generated initial password does not reset an existing account.

Stop the app before copying its entire private data directory. Back up the matching Umbrel seed securely and separately. Restore both with original ownership and the same PostgreSQL major version. The encryption key depends on that seed.

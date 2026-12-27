# Gathio on Umbrel

An event planner with RSVPs, guest limits and calendar exports

## First event

Trust the certificate of your Umbrel and open Gathio using its local hostname. Choose New Event, enter the date, time zone, meeting place and host details, then save. No separate Gathio account is needed. Bookmark the full private editing URL immediately. Without email delivery there is no recovery message. Share only the guest URL, and never share your Umbrel credentials. Guests need their own authorized access to this Umbrel; this is not a public invitation server.

## Operation

The bundled configuration disables outbound mail, federation and automatic expiry. Email notifications and remote Fediverse RSVPs are unavailable. Calendar downloads stay local; links to external calendar or map providers can disclose event details when opened. Keep host and attendee information private. Do not expose MongoDB or forward the web port around the proxy.

MongoDB 8 requires an AVX-capable x86-64 CPU or ARMv8.2-A or newer. Stop the app before backing up the entire data directory, including database and uploaded images. Preserve the Umbrel seed securely and separately. Restore the matching data and seed with the same package version while stopped, then reopen a saved event and check its image and guest list.

[Documentation](https://docs.gath.io) · [Source](https://github.com/lowercasename/gathio/tree/v1.7.1)

# NetBox on Umbrel

A network inventory for racks, sites and IP addresses

Use the Umbrel hostname, not a raw IP address. Set a real email for `admin` before using password recovery and configure mail separately. The initial account is created only once. If you rename Umbrel, update ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS in `data/config/configuration.py` while stopped.

Back up the entire stopped app including PostgreSQL, configuration, media and queue data. Retain the original app seed for restores. Protect the backup as it contains secrets. Only run trusted custom scripts. External API tools must also pass Umbrel authentication.

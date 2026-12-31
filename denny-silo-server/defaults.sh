#!/bin/sh
# Run as the unprivileged Silo user after the image prepares its local
# database and before Silo can probe direct connections or map router ports.
set -eu
export HOME=/config/silo
cd "$HOME"
query() {
    psql -X -qAt -v ON_ERROR_STOP=1 -h /run/postgresql -U silo -d silo "$@"
}

# Let Silo handle all migrations, including its pre-upgrade backup policy.
# An initialized database follows the normal upgrade path at server start.
initialized=$(query -c "SELECT to_regclass('public.server_settings') IS NOT NULL")
if [ "$initialized" = f ]; then
    silo -migrate-only
fi

# Seed only missing defaults before the first account is created. Keep any
# choices an administrator has already made, including after a restore.
query <<'SQL'
INSERT INTO public.server_settings (key, value)
SELECT setting, 'false'
FROM (VALUES ('direct_connections.enabled'), ('direct_connections.port_mapping')) AS defaults(setting)
WHERE NOT EXISTS (SELECT 1 FROM public.users)
ON CONFLICT (key) DO NOTHING;
SQL

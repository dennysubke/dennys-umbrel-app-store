#!/bin/sh
set -eu

# Run downloads outside the editor's startup path. Failed imports can resume the next day.
while :; do
  if [ ! -f /app/exports/.template-fonts-v1 ]; then
    if python manage.py sync_fonts anton archivo crimson-text great-vibes inter josefin-sans manrope oswald pinyon-script playfair-display poppins --subsets latin,latin-ext; then
      touch /app/exports/.template-fonts-v1
    fi
  fi
  python manage.py sync_element_packs || echo 'Element packs will be retried.' >&2
  python manage.py sync_models || echo 'The background removal model will be retried.' >&2
  python manage.py collab_maintenance
  python manage.py purge_trash
  python manage.py purge_exports
  sleep 86400
done

export APP_DENNY_ADMIDIO_ADMIDIO_DB_PASSWORD="$(derive_entropy "app-denny-admidio-seed-database")"
export APP_DENNY_ADMIDIO_MARIADB_ROOT_PASSWORD="$(derive_entropy "app-denny-admidio-seed-maintenance")"

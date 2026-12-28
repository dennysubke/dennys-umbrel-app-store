export APP_DENNY_EONVELOPE_ROOT="$(derive_entropy "denny-eonvelope-mariadb-root")"
export APP_DENNY_EONVELOPE_DATABASE_PASSWORD="$(derive_entropy "app-denny-eonvelope-seed-database")"
export APP_DENNY_EONVELOPE_SECRET_KEY="$(derive_entropy "app-denny-eonvelope-seed-django")"

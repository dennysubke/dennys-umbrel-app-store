export APP_DENNY_SEATSURFING_CRYPT_KEY="$(derive_entropy "app-denny-seatsurfing-seed-encryption" | cut -c1-32)"
export APP_DENNY_SEATSURFING_POSTGRES_PASSWORD="$(derive_entropy "app-denny-seatsurfing-seed-database")"
export APP_DENNY_SEATSURFING_ROOT_PASSWORD="$(derive_entropy "app-denny-seatsurfing-seed-dbadmin")"

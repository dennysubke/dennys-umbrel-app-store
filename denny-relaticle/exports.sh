export APP_DENNY_RELATICLE_APP_KEY="$(derive_entropy "app-denny-relaticle-seed-application" | cut -c1-32)"
export APP_DENNY_RELATICLE_DB_PASSWORD="$(derive_entropy "app-denny-relaticle-seed-database")"
export APP_DENNY_RELATICLE_REVERB_APP_SECRET="$(derive_entropy "app-denny-relaticle-seed-broadcast")"

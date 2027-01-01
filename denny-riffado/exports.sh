export APP_DENNY_RIFFADO_POSTGRES_PASSWORD="$(derive_entropy "app-denny-riffado-seed-database")"
export APP_DENNY_RIFFADO_BETTER_AUTH_SECRET="$(derive_entropy "app-denny-riffado-seed-auth")"
export APP_DENNY_RIFFADO_ENCRYPTION_KEY="$(derive_entropy "app-denny-riffado-seed-encryption" | cut -c1-64)"

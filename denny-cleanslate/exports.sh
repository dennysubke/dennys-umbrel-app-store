export APP_DENNY_CLEANSLATE_ADMIN="$(derive_entropy "app-denny-cleanslate-seed-admin")"
export APP_DENNY_CLEANSLATE_SIGNING="$(derive_entropy "app-denny-cleanslate-seed-jwt")"
export APP_DENNY_CLEANSLATE_DATABASE="$(derive_entropy "app-denny-cleanslate-seed-postgres")"

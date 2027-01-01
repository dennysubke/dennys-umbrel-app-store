export APP_DENNY_OXICLOUD_DB_PASSWORD="$(derive_entropy "app-denny-oxicloud-seed-database")"
export APP_DENNY_OXICLOUD_ROOT_PASSWORD="$(derive_entropy "app-denny-oxicloud-seed-root")"
export APP_DENNY_OXICLOUD_AUTH_SECRET="$(derive_entropy "app-denny-oxicloud-seed-auth")"

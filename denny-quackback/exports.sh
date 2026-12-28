export APP_DENNY_QUACKBACK_SECRET_KEY="$(derive_entropy "app-denny-quackback-seed-signing")"
export APP_DENNY_QUACKBACK_SETUP_TOKEN="$(derive_entropy "app-denny-quackback-seed-bootstrap")"
export APP_DENNY_QUACKBACK_S3_SECRET_ACCESS_KEY="$(derive_entropy "app-denny-quackback-seed-storage")"
export APP_DENNY_QUACKBACK_DB_PASSWORD="$(derive_entropy "app-denny-quackback-seed-pg")"

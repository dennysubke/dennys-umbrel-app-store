export APP_DENNY_SMARTFLOWSOCIAL_ROOT_PASSWORD="$(derive_entropy "app-denny-smartflowsocial-seed-db-root")"
export APP_DENNY_SMARTFLOWSOCIAL_DB_PASSWORD="$(derive_entropy "app-denny-smartflowsocial-seed-db-role")"
export APP_DENNY_SMARTFLOWSOCIAL_SESSION_SECRET="$(derive_entropy "app-denny-smartflowsocial-seed-session")"
export APP_DENNY_SMARTFLOWSOCIAL_CRON_SECRET="$(derive_entropy "app-denny-smartflowsocial-seed-cron")"

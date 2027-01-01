export APP_DENNY_LITELLM_LITELLM_MASTER_KEY="$(derive_entropy "app-denny-litellm-seed-master")"
export APP_DENNY_LITELLM_LITELLM_SALT_KEY="$(derive_entropy "app-denny-litellm-seed-salt")"
export APP_DENNY_LITELLM_POSTGRES_PASSWORD="$(derive_entropy "app-denny-litellm-seed-database")"

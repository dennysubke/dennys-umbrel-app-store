export APP_DENNY_AUREUSERP_DB_PASSWORD="$(derive_entropy "app-denny-aureuserp-seed-database")"
export APP_DENNY_AUREUSERP_ROOT_PASSWORD="$(derive_entropy "app-denny-aureuserp-seed-mysql")"
export APP_DENNY_AUREUSERP_KEY_MATERIAL="$(derive_entropy "app-denny-aureuserp-seed-app")"

export APP_DENNY_ATLAS_CMMS_DB_PASSWORD="$(derive_entropy "app-denny-atlas-cmms-seed-database")"
export APP_DENNY_ATLAS_CMMS_ROOT_PASSWORD="$(derive_entropy "app-denny-atlas-cmms-seed-postgres")"
export APP_DENNY_ATLAS_CMMS_JWT_SECRET_KEY="$(derive_entropy "app-denny-atlas-cmms-seed-jwt")"
export APP_DENNY_ATLAS_CMMS_STORAGE_SECRET="$(derive_entropy "app-denny-atlas-cmms-seed-storage")"

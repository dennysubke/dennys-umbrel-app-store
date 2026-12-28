export APP_DENNY_MEERKAT_CRM_JWT_SECRET_KEY="$(derive_entropy "app-denny-meerkat-crm-seed-signing")"
export APP_DENNY_MEERKAT_CRM_MEERKAT_KEY="$(derive_entropy "app-denny-meerkat-crm-seed-storage")"

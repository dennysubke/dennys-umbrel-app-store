export APP_DENNY_MYDIA_SECRET_KEY_BASE="$(derive_entropy "app-denny-mydia-seed-phoenix")"
export APP_DENNY_MYDIA_GUARDIAN_SECRET_KEY="$(derive_entropy "app-denny-mydia-seed-guardian")"

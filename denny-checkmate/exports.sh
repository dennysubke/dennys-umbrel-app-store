export APP_DENNY_CHECKMATE_SETUP_TOKEN="$(derive_entropy "app-denny-checkmate-seed-setup")"
export APP_DENNY_CHECKMATE_JWT_SECRET="$(derive_entropy "app-denny-checkmate-seed-session")"
export APP_DENNY_CHECKMATE_ENCRYPTION_KEY="$(derive_entropy "app-denny-checkmate-seed-encryption")"

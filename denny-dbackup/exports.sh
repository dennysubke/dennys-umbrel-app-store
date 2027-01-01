export APP_DENNY_DBACKUP_ENCRYPTION_KEY="$(derive_entropy "app-denny-dbackup-seed-credentials")"
export APP_DENNY_DBACKUP_BETTER_AUTH_SECRET="$(derive_entropy "app-denny-dbackup-seed-session")"

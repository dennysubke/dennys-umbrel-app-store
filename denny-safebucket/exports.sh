export APP_DENNY_SAFEBUCKET_MFA="$(derive_entropy "app-denny-safebucket-seed-mfa" | cut -c1-32)"
export APP_DENNY_SAFEBUCKET_TOKEN="$(derive_entropy "app-denny-safebucket-seed-token")"
export APP_DENNY_SAFEBUCKET_STORAGE="$(derive_entropy "app-denny-safebucket-seed-storage")"

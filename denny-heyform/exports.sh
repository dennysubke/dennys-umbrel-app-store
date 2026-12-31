export APP_DENNY_HEYFORM_SESSION_KEY="$(derive_entropy "app-denny-heyform-seed-session")"
export APP_DENNY_HEYFORM_FORM_ENCRYPTION_KEY="$(derive_entropy "app-denny-heyform-seed-forms")"
export APP_DENNY_HEYFORM_INTEGRATION_ENCRYPTION_KEY="$(derive_entropy "app-denny-heyform-seed-integrations")"

export APP_DENNY_BAR_ASSISTANT_APP_KEY="base64:$(derive_entropy "app-denny-bar-assistant-seed-laravel" | openssl dgst -sha256 -binary | base64)"
export APP_DENNY_BAR_ASSISTANT_MEILISEARCH_KEY="$(derive_entropy "app-denny-bar-assistant-seed-index")"

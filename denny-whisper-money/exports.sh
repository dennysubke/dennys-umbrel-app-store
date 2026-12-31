export APP_DENNY_WHISPER_MONEY_APP_KEY="base64:$(derive_entropy "app-denny-whisper-money-seed-laravel" | openssl dgst -sha256 -binary | base64)"
export APP_DENNY_WHISPER_MONEY_DB_PASSWORD="$(derive_entropy "app-denny-whisper-money-seed-database")"
export APP_DENNY_WHISPER_MONEY_MYSQL_ROOT_PASSWORD="$(derive_entropy "app-denny-whisper-money-seed-root")"

export APP_DENNY_M3U_EDITOR_PG_PASSWORD="$(derive_entropy "app-denny-m3u-editor-seed-postgres")"
export APP_DENNY_M3U_EDITOR_M3U_PROXY_TOKEN="$(derive_entropy "app-denny-m3u-editor-seed-proxy")"
export APP_DENNY_M3U_EDITOR_REDIS_PASSWORD="$(derive_entropy "app-denny-m3u-editor-seed-redis")"

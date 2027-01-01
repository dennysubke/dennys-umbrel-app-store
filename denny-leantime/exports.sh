export APP_DENNY_LEANTIME_LEAN_DB_PASSWORD="$(derive_entropy "app-denny-leantime-seed-lean-database")"
export APP_DENNY_LEANTIME_LEAN_SESSION_PASSWORD="$(derive_entropy "app-denny-leantime-seed-lean-session")"
export APP_DENNY_LEANTIME_MYSQL_ROOT_PASSWORD="$(derive_entropy "app-denny-leantime-seed-mysql-root")"

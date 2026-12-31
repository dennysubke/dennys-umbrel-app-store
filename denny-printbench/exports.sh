export APP_DENNY_PRINTBENCH_DB_PASSWORD="$(derive_entropy "app-denny-printbench-seed-database")"
export APP_DENNY_PRINTBENCH_ROOT_PASSWORD="$(derive_entropy "app-denny-printbench-seed-root")"
export APP_DENNY_PRINTBENCH_AUTH_SECRET="$(derive_entropy "app-denny-printbench-seed-auth")"

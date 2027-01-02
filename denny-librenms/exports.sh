export APP_DENNY_LIBRENMS_DB_PASSWORD="$(derive_entropy "app-denny-librenms-seed-database")"
export APP_DENNY_LIBRENMS_LIBRENMS_SNMP_COMMUNITY="$(derive_entropy "app-denny-librenms-seed-snmp")"

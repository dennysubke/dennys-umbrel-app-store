# Keep the key for settings independent of the password shown in Umbrel.
export APP_DENNY_IMMICH_MEMORIES_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-settings-encryption")"

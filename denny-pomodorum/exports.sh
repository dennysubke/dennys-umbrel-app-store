export APP_DENNY_POMODORUM_WEB_SYNC_PAIRING_SECRET="$(derive_entropy "app-denny-pomodorum-seed-pairing")"
export APP_DENNY_POMODORUM_WEB_E2EE_PASSPHRASE="$(derive_entropy "app-denny-pomodorum-seed-workspace")"

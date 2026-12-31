export APP_DENNY_HYCANVAS_JWT_SECRET="$(derive_entropy "app-denny-hycanvas-seed-jwt-signing")"
export APP_DENNY_HYCANVAS_POSTGRES_PASSWORD="$(derive_entropy "app-denny-hycanvas-seed-database-password")"

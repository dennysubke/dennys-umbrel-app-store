-- Only the PostgreSQL entrypoint needs superuser rights.
\getenv app_password ZITADEL_DB_PASSWORD
CREATE ROLE zitadel LOGIN PASSWORD :'app_password';
ALTER DATABASE zitadel OWNER TO zitadel;

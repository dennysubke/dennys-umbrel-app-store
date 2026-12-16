-- Only on a new cluster. The Haben migrator grants the runtime role its rights.
\getenv app_password HABEN_DB_PASSWORD
CREATE ROLE haben_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD :'app_password';

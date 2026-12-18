-- Run once during initialization of the private PostgreSQL database.
\getenv app_password WANDERGRID_DB_PASSWORD
CREATE ROLE wandergrid LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
GRANT USAGE, CREATE ON SCHEMA public TO wandergrid;

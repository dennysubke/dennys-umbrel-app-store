-- PostGIS initializes the spatial extensions first. Flyway runs as the app role.
\getenv app_password GEOPULSE_DB_PASSWORD
CREATE ROLE geopulse LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
ALTER DATABASE geopulse OWNER TO geopulse;

-- The application owns its database and runs migrations without superuser rights.
\getenv app_password OPENARCHIVER_DB_PASSWORD
CREATE ROLE archiver LOGIN PASSWORD :'app_password';
ALTER DATABASE openarchiver OWNER TO archiver;

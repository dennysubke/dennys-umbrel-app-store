-- Only this database belongs to the application. Keep the cluster role separate.
\getenv app_password MEDIKEEP_DB_PASSWORD
CREATE ROLE medikeep LOGIN PASSWORD :'app_password';
ALTER DATABASE medical_records OWNER TO medikeep;

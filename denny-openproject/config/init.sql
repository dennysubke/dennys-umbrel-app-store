-- Keep the bootstrap administrator out of Rails and the background worker.
\getenv app_password OPENPROJECT_DB_PASSWORD
CREATE ROLE openproject LOGIN PASSWORD :'app_password';
ALTER DATABASE openproject OWNER TO openproject;
-- Match the namespace used by the upstream extension migrations.
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA pg_catalog;
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA pg_catalog;
CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA pg_catalog;
CREATE EXTENSION IF NOT EXISTS unaccent WITH SCHEMA pg_catalog;

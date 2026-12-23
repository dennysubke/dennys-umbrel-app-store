-- Only the database container needs the cluster administrator credentials.
\getenv app_password STREAMYSTATS_DB_PASSWORD
CREATE ROLE streamystats LOGIN PASSWORD :'app_password';
ALTER DATABASE streamystats OWNER TO streamystats;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;

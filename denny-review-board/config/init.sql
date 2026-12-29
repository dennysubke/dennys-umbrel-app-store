\getenv app_pw DB_PASSWORD
CREATE ROLE reviewboard LOGIN PASSWORD :'app_pw';
CREATE EXTENSION IF NOT EXISTS pg_trgm;
GRANT CREATE ON SCHEMA public TO reviewboard;
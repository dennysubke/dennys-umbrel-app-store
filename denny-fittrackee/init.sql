-- Load spatial functions as the cluster administrator, then grant FitTrackee
-- its own database for migrations without cluster administration rights.
CREATE EXTENSION IF NOT EXISTS postgis;
\getenv app_password FITTRACKEE_DB_PASSWORD
CREATE ROLE fittrackee LOGIN PASSWORD :'app_password';
ALTER DATABASE fittrackee OWNER TO fittrackee;

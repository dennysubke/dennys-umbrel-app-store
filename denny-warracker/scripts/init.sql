-- Warracker runs migrations as the owner of its own database only.
\getenv app_password WARRACKER_DB_PASSWORD
CREATE ROLE warracker LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
ALTER DATABASE warracker OWNER TO warracker;

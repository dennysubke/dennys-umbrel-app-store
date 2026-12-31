\set ON_ERROR_STOP on
\getenv apppass PDM_PASSWORD
CREATE ROLE pdm_user LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'apppass';
ALTER DATABASE pdm OWNER TO pdm_user;
-- The image runs its bundled 01-schema.sql in a new psql connection.
ALTER ROLE postgres IN DATABASE pdm SET role = 'pdm_user';

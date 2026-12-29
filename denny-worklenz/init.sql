\set ON_ERROR_STOP on
\getenv apppass WORKLENZ_PASSWORD
CREATE ROLE worklenz LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'apppass';
ALTER DATABASE worklenz_db OWNER TO worklenz;
SET ROLE worklenz;
CREATE TABLE schema_migrations (version TEXT PRIMARY KEY, applied_at TIMESTAMP DEFAULT now());
\i /schema/0_extensions.sql
\i /schema/1_tables.sql
\i /schema/indexes.sql
\i /schema/4_functions.sql
\i /schema/triggers.sql
\i /schema/3_views.sql
\i /schema/2_dml.sql
CREATE TABLE public.worklenz_compose_fresh_install (id boolean PRIMARY KEY DEFAULT true CHECK (id));
INSERT INTO public.worklenz_compose_fresh_install DEFAULT VALUES;
RESET ROLE;
\i /schema/5_database_user.sql

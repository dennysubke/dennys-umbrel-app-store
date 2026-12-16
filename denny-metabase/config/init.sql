\set ON_ERROR_STOP on
\getenv app_password METABASE_PASSWORD
CREATE ROLE metabase LOGIN PASSWORD :'app_password';
CREATE DATABASE metabase OWNER metabase;
REVOKE ALL ON DATABASE metabase FROM PUBLIC;

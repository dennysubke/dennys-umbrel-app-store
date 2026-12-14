\set ON_ERROR_STOP on
\getenv app_password FORMBRICKS_PASSWORD
\getenv spice_password SPICEDB_PASSWORD
CREATE ROLE formbricks LOGIN PASSWORD :'app_password';
CREATE ROLE spicedb LOGIN PASSWORD :'spice_password';
CREATE DATABASE formbricks OWNER formbricks;
CREATE DATABASE spicedb OWNER spicedb;
REVOKE CONNECT ON DATABASE formbricks FROM PUBLIC;
REVOKE CONNECT ON DATABASE spicedb FROM PUBLIC;
\connect formbricks
CREATE EXTENSION IF NOT EXISTS vector;

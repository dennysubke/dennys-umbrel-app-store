\set ON_ERROR_STOP on
\getenv writer_password WRITER_PASSWORD
\getenv reader_password READER_PASSWORD
CREATE ROLE observer LOGIN PASSWORD :'writer_password';
CREATE ROLE dashboard LOGIN PASSWORD :'reader_password';
CREATE DATABASE observations OWNER observer;
\connect observations
REVOKE ALL ON DATABASE observations FROM PUBLIC;
GRANT CONNECT ON DATABASE observations TO dashboard;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO dashboard;
ALTER DEFAULT PRIVILEGES FOR ROLE observer IN SCHEMA public GRANT SELECT ON TABLES TO dashboard;
ALTER ROLE dashboard SET default_transaction_read_only = on;

-- Executed by the PostgreSQL entrypoint only on an empty data directory.
\getenv api_password TYPETYPE_API_PASSWORD
\getenv dl_password TYPETYPE_DL_PASSWORD
CREATE ROLE typetype LOGIN PASSWORD :'api_password';
CREATE ROLE downloader LOGIN PASSWORD :'dl_password';
CREATE DATABASE typetype OWNER typetype;
CREATE DATABASE typetype_downloader OWNER downloader;
REVOKE CONNECT ON DATABASE typetype FROM PUBLIC;
REVOKE CONNECT ON DATABASE typetype_downloader FROM PUBLIC;

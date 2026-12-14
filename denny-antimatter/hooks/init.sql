-- Only the PostgreSQL entrypoint has cluster administration privileges.
\getenv app_password ANTIMATTER_DB_PASSWORD
CREATE ROLE antimatter LOGIN PASSWORD :'app_password';
CREATE DATABASE antimatter OWNER antimatter TEMPLATE template0 ENCODING 'UTF8';

\getenv app_password SILENTSUITE_PASSWORD
CREATE ROLE silentsuite LOGIN PASSWORD :'app_password';
CREATE DATABASE silentsuite OWNER silentsuite TEMPLATE template0 ENCODING 'UTF8';

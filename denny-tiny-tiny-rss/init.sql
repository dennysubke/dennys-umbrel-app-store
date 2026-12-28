\getenv app_password APP_ROLE_PASSWORD
CREATE ROLE reader LOGIN PASSWORD :'app_password';
CREATE DATABASE reader OWNER reader;

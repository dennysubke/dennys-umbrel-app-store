\getenv app_password NAMETAG_DB_PASSWORD
CREATE ROLE nametag LOGIN PASSWORD :'app_password';
CREATE DATABASE nametag OWNER nametag;

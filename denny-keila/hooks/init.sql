\getenv app_password KEILA_DB_PASSWORD
CREATE ROLE keila LOGIN PASSWORD :'app_password';
CREATE DATABASE keila OWNER keila TEMPLATE template0 ENCODING 'UTF8';

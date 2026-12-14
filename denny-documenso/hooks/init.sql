\getenv app_password DOCUMENSO_PASSWORD
CREATE ROLE documenso LOGIN PASSWORD :'app_password';
CREATE DATABASE documenso OWNER documenso TEMPLATE template0 ENCODING 'UTF8';

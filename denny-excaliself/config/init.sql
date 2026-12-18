\getenv app_password EXCALISELF_PASSWORD
CREATE ROLE excaliself LOGIN PASSWORD :'app_password';
CREATE DATABASE excaliself OWNER excaliself TEMPLATE template0 ENCODING 'UTF8';

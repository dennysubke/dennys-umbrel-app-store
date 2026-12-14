\getenv app_password SPLIIT_PASSWORD
CREATE ROLE spliit LOGIN PASSWORD :'app_password';
CREATE DATABASE spliit OWNER spliit TEMPLATE template0 ENCODING 'UTF8';

\getenv app_password OPENBUDGETEER_DB_PASSWORD
CREATE ROLE openbudgeteer LOGIN PASSWORD :'app_password';
CREATE DATABASE openbudgeteer OWNER openbudgeteer;

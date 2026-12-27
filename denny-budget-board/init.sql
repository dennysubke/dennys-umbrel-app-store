\getenv app_password BUDGET_DB_PASSWORD
CREATE ROLE budget LOGIN PASSWORD :'app_password';
CREATE DATABASE budget OWNER budget;

\getenv app_password APP_ROLE_PASSWORD
CREATE ROLE journal LOGIN PASSWORD :'app_password';
CREATE DATABASE journal OWNER journal;

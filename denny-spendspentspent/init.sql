\getenv app_password SSS_DB_PASSWORD
CREATE ROLE sss LOGIN PASSWORD :'app_password';
CREATE DATABASE sss OWNER sss;

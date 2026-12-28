\getenv app_password APP_ROLE_PASSWORD
CREATE ROLE kyoo LOGIN PASSWORD :'app_password';
CREATE DATABASE kyoo OWNER kyoo;

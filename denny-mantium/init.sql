\getenv app_password APP_ROLE_PASSWORD
CREATE ROLE mantium LOGIN PASSWORD :'app_password';
CREATE DATABASE mantium OWNER mantium;

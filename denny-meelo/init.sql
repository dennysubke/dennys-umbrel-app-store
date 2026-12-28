\getenv app_password APP_ROLE_PASSWORD
CREATE ROLE meelo LOGIN PASSWORD :'app_password';
CREATE DATABASE meelo OWNER meelo;

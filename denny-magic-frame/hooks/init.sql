\getenv app_password MAGIC_FRAME_PASSWORD
CREATE ROLE magicframe LOGIN PASSWORD :'app_password';
CREATE DATABASE magicdashboard OWNER magicframe TEMPLATE template0 ENCODING 'UTF8';

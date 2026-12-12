-- Give Zulip its own database without cluster administration privileges.
\getenv app_password ZULIP_DB_PASSWORD
CREATE ROLE zulip LOGIN PASSWORD :'app_password';
CREATE DATABASE zulip OWNER zulip TEMPLATE template0 ENCODING 'UTF8' LC_COLLATE 'C.UTF-8' LC_CTYPE 'C.UTF-8';

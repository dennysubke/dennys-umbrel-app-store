-- Give Django its own database without cluster administration rights.
\getenv app_password WYGIWYH_DB_PASSWORD
CREATE ROLE wygiwyh LOGIN PASSWORD :'app_password';
ALTER DATABASE wygiwyh OWNER TO wygiwyh;

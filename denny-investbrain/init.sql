\getenv app_password INVESTBRAIN_DB_PASSWORD
CREATE ROLE investbrain LOGIN PASSWORD :'app_password';
CREATE DATABASE investbrain OWNER investbrain;

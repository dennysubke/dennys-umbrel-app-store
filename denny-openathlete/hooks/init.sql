-- Install pgvector as the cluster administrator. Prisma then runs migrations
-- as the owner of the application database without cluster-wide privileges.
\getenv app_password OPENATHLETE_DB_PASSWORD
CREATE ROLE openathlete LOGIN PASSWORD :'app_password';
CREATE DATABASE openathlete OWNER openathlete TEMPLATE template0 ENCODING 'UTF8';
\connect openathlete
CREATE EXTENSION IF NOT EXISTS vector;

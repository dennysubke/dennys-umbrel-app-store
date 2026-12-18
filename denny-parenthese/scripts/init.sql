-- Prisma manages its own tables and migrations in this database.
\getenv app_password PARENTHESE_DB_PASSWORD
CREATE ROLE parenthese LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
GRANT USAGE, CREATE ON SCHEMA public TO parenthese;

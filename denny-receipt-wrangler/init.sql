-- Receipt Wrangler only needs to own its database.
\getenv app_password RECEIPT_WRANGLER_DB_PASSWORD
CREATE ROLE wrangler LOGIN PASSWORD :'app_password';
ALTER DATABASE wrangler OWNER TO wrangler;

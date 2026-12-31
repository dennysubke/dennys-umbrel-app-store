\set ON_ERROR_STOP on
SET ROLE NONE;
ALTER ROLE postgres IN DATABASE pdm RESET role;
SET ROLE pdm_user;
\set verifier `cat /seed/verifier`
BEGIN;
INSERT INTO users (username,display_name,password_hash,role)
VALUES ('admin','Administrator',:'verifier','admin');
DO $check$
BEGIN
 IF NOT EXISTS (SELECT FROM users WHERE username='admin' AND password_hash ~ '^100000\.[A-Za-z0-9+/]{22}==\.[A-Za-z0-9+/]{43}=$') THEN
   RAISE EXCEPTION 'Missing initial administrator';
 END IF;
END $check$;
COMMIT;

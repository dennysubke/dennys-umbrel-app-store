-- Workout.cool runs migrations as the owner of its own database only.
\getenv app_password WORKOUT_COOL_DB_PASSWORD
CREATE ROLE workout_cool LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
ALTER DATABASE workout_cool OWNER TO workout_cool;

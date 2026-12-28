export APP_DENNY_WORKOUT_CHALLENGE_SECRET_KEY="$(derive_entropy "app-denny-workout-challenge-seed-django")"
export APP_DENNY_WORKOUT_CHALLENGE_POSTGRES_PASSWORD="$(derive_entropy "app-denny-workout-challenge-seed-database")"

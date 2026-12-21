# Workout.cool on Umbrel

Install the app from [Denny’s Umbrel Community Store](https://appstore.subke.cloud/). Open it from the Umbrel dashboard and keep **Require Umbrel login** on. The HTTPS address uses port 53847. If prompted, trust your Umbrel home network certificate.

## First workout

1. Choose **Sign up** with your email and a unique password. Use email and password even if the upstream login page also shows Google.
2. Select your equipment, choose muscle groups on the body map and review the suggestions. Shuffle individual exercises or change their order before starting.
3. Tap an exercise thumbnail to view its instructions. The video pane plays a local one-minute rest countdown. The hosted video library and coaching programs are not included.
4. Sign in before logging a session. Enter whole-number weights and reps, complete the workout and check your history.

## Access and storage

This package uses [Snouzy’s official 1.3.2 image](https://github.com/Snouzy/workout-cool/pkgs/container/workout-cool). The [1.3.3 release](https://github.com/Snouzy/workout-cool/releases/tag/v1.3.3) changed how training sessions are scoped to their owner. Treat this installation as a personal training log. Do not share access or expose it to the public internet. One local account is allowed. A unique index enforces this even if the sign-up form is reopened.

The app and its private PostgreSQL database run behind the Umbrel proxy. Only the proxy has access to Umbrel’s main network. Both services prevent privilege escalation. The web process runs as UID 1000 without Linux capabilities. The database role owns only the app database. Umbrel derives the database passwords and the application secret independently. Back up the app data and your Umbrel recovery information together. Restoring only the database on an installation with a different app secret can prevent sign-in.

The optional SMTP settings enable password resets. Use your provider’s outgoing server and sender address. Leave SMTP_SECURE off for STARTTLS on port 587 or enable it for implicit TLS on port 465. Google login, billing and external coaching services have no credentials.

## Catalog and credits

The first startup applies the packaged Prisma migration and imports the catalog in one transaction. Restarts leave the existing catalog and workout history intact.

- [Workout.cool 1.3.2](https://github.com/Snouzy/workout-cool/tree/6c41926987466745a1ca193c2c4dbbea6bcd187f) by Mathias Bradiceanu provides the UI, logo and equipment illustrations under the [MIT license](https://github.com/Snouzy/workout-cool/blob/v1.3.2/LICENSE).
- The text for 897 exercises comes from [Free Exercise DB](https://github.com/yuhonas/free-exercise-db/tree/a304abf2afcf2d2e89db658431f2a1ae52b5ebf1) under [The Unlicense](https://github.com/yuhonas/free-exercise-db/blob/a304abf2afcf2d2e89db658431f2a1ae52b5ebf1/LICENSE). The bundled JSON omits the image references and force field. The importer translates the exercise categories and equipment into Workout.cool attributes. The builder filters the catalog by available equipment and muscle groups. It excludes stretches from workout suggestions.

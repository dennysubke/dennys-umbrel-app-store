# Pydio Cells on Umbrel

A private workspace for files and team collaboration

Open the app using the local Umbrel hostname. Wait for automatic database setup on the first launch. Sign in as `admin` with the generated password, then change it. Configure mail separately for invitations. Only use trusted accounts. Native clients and anonymous links cannot bypass Umbrel authentication.

Keep the container hostname stable. Stop the app before backing up all of `data/config` and `data/database` together. Keep the Umbrel app seed for recovery. This package does not mount personal folders.

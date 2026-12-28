# Ignidash on Umbrel

A financial planner for comparing long-term savings scenarios

Open Ignidash through Umbrel. Wait for initial setup, select Sign up and enter your name, email and a strong password. Save it securely because password reset email is not configured. Umbrel login protects all browser traffic, including live plan updates.

The web gateway sends only the sync WebSocket to Convex. Authentication runs through the app. No separate database port or administration dashboard is exposed. Use the normal Umbrel hostname. AI, external sign-in, email and billing integrations are not configured.

Stop Ignidash before backing up the complete data directory. Keep the matching Umbrel secrets and protect the backup like a password. Restore the whole directory with its original ownership. Check upstream migration requirements before changing Convex versions.

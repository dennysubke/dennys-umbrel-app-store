# GoCron on Umbrel

A job scheduler with YAML configuration and searchable run history

Sign in through Umbrel. Open Scheduler check and select Run. The included manual job prints a short message and never runs on a timer. Edit data/config/config.yaml to add a schedule. Use UTC unless you set another time zone. Configuration changes reload automatically.

Treat the YAML file as executable code. Jobs run as an unprivileged user in this container only. Use commands already installed in the image. Keep the software list and terminal allowlist empty. Host control, Docker commands, network tasks and startup package installation are not supported.

Configuration and SQLite history share data/config. The default retention is seven days. Stop the app before backing up or restoring the whole directory. A missing configuration is initialized with the manual check at startup.

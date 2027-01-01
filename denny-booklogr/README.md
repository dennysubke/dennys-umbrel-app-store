# BookLogr on Umbrel

A personal reading log for your books

Open the HTTPS tile through Umbrel and sign in with the generated credentials. Change the BookLogr password in account settings before sharing access. The initial account is created only on an empty database. Its profile is hidden and registration is disabled.

The upstream client files are copied from the pinned web image, with the API endpoint set to the Umbrel HTTPS address. The bundled Nginx server does not run. Gunicorn serves the client and the upstream API on one origin. Access through a different hostname may not work. The SQLite database, profile pictures and exports live under data/instance. Stop BookLogr before backing up the data folder. Cover lookups and book search can contact external providers.

[BookLogr source](https://github.com/Mozzo1000/booklogr/tree/v1.12.0) · Apache-2.0.

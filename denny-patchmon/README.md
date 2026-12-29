# PatchMon on Umbrel

A Linux package inventory and patch management dashboard

Sign in through Umbrel, create your PatchMon administrator and enable two-factor authentication. Confirm the HTTPS address and port in the wizard. Each agent must resolve this name and trust its certificate. Never disable certificate checks or publish the service to the internet.

Enroll only Linux machines you administer. Treat enrollment commands as secrets. Agent routes and the patch run subpaths under /api/v1/patching/runs/ use PatchMon authentication instead of the interactive Umbrel login. This includes run details and actions, which require a signed-in PatchMon user with the corresponding permissions. This package targets package inventory and patching, not optional Docker inventory, compliance uploads or the Guacamole remote desktop service. No host socket or host filesystem is mounted.

Back up the entire app directory together with your Umbrel secrets before migration.
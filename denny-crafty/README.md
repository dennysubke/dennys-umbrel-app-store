# Crafty Controller

A web dashboard for managing Minecraft servers

## First login

1. On your Umbrel home screen, open Crafty Controller's **Settings → Default credentials** and copy the password.
2. Open Crafty Controller and sign in as `admin`. Leave the MFA field blank on your first login.
3. Open your Crafty profile to change the password or set up an authenticator.

## Already installed before 4.11.0-umbrel.1?

Keep using your existing Crafty password and your authenticator code if you enabled MFA. If you never signed in, open the terminal on your Umbrel host and run this command while Crafty is running.

```sh
sudo docker exec crafty_container cat /crafty/app/config/default-creds.txt
```

Copy the value of `password` and sign in as `admin` with the MFA field blank.

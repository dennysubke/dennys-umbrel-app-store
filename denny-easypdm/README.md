# EasyPDM on Umbrel

A revision tracker for CAD parts and assemblies

## First project

Sign in as **admin** with the initial password displayed by Umbrel and change it immediately. This replaces the upstream first-run default before the web server starts. The installation password cannot reset an existing database. Create a project and add an assembly or a part. Work in the browser: external CAD add-ons, download bridges and scripts cannot pass through the Umbrel login. Do not share Umbrel credentials.

## Storage

Keep the default storage locations. `data/files` contains the storage, settings, application logs and exports. `data/postgres` holds the PostgreSQL 18 cluster. Stop the app before copying both directories and restore them together with their original ownership and the same Umbrel installation secrets. Treat the entire backup as private. An offline initializer creates a salted password verifier in `data/seed` for the first database startup; that file is regenerated, not a backup. The database is isolated and the application connects as a non-superuser. No external ports other than the authenticated web proxy are published.

## Credits

[EasyPDM v27.1.1](https://github.com/pawelcel/EasyPDM/tree/v27.1.1). Original cube and English demonstration views from `site/images`. The initializer uses the format documented in `EasyPDM.Api/PasswordHasher.cs`.

MIT License

Copyright (c) 2026 Paweł Celmer

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

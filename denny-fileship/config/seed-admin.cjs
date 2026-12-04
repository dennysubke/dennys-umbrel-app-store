// Run after the upstream migrations, before the HTTP listener or default-user task starts.
const { createRequire } = require('node:module');
const { randomUUID } = require('node:crypto');
const fromFileship = createRequire(process.cwd() + '/.output/server/index.mjs');
const { Client } = fromFileship('pg');
const { hash } = fromFileship('argon2');

async function seed() {
  const db = new Client({ connectionString: process.env.DATABASE_URL });
  await db.connect();
  try {
    await db.query('BEGIN');
    await db.query('LOCK TABLE "User" IN SHARE ROW EXCLUSIVE MODE');
    const users = await db.query('SELECT 1 FROM "User" LIMIT 1');
    if (!users.rowCount) {
      const password = process.env.INITIAL_ADMIN_PASSWORD;
      if (!/^[a-f0-9]{32}$/.test(password || '')) throw new Error('Missing Umbrel credential');
      const user = randomUUID();
      const folder = randomUUID();
      await db.query(
        `INSERT INTO "User" (id, username, password, "superAdmin", permissions, limits, domains)
         VALUES ($1, 'admin', $2, true, ARRAY['Admin']::"UserPermission"[], $3, '{}')`,
        [user, await hash(password), { backupLimit: -1, usableSpace: -1 }],
      );
      await db.query('INSERT INTO "Folder" (id, name, public, "authorId") VALUES ($1, $2, false, $3)', [folder, 'Inbox', user]);
      await db.query('INSERT INTO "Inbox" (id, "userId", "folderId") VALUES ($1, $2, $3)', [randomUUID(), user, folder]);
    }
    await db.query('COMMIT');
  } finally {
    // Closing also rolls back the transaction on error.
    await db.end();
  }
}

seed().catch((error) => {
  console.error('Cannot initialize Fileship administrator:', error.message);
  process.exitCode = 1;
});

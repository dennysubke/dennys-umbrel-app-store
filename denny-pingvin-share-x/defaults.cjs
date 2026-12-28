// Set only missing defaults. Loading config.yaml would lock the entire admin UI.
const { PrismaClient } = require('@prisma/client');
const db = new PrismaClient();
async function configure() {
  const origin = new URL(process.env.APP_ORIGIN);
  if (origin.protocol !== 'https:') throw new Error('HTTPS required');
  await db.$transaction([
    db.config.updateMany({where: {category: 'general', name: 'appUrl', value: null}, data: {value: origin.origin}}),
    db.config.updateMany({where: {category: 'security', name: 'secureCookies', value: null}, data: {value: 'true'}})
  ]);
}
configure().catch(() => {
  console.error('Unable to configure the initial Pingvin settings');
  process.exitCode = 1;
}).finally(() => db.$disconnect());

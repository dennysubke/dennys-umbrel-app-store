// Provision a reserved local identity before the web listener opens. Never
// verify a real email, promote an existing user or reset a changed password.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const load = (file) => import(pathToFileURL(resolve('build/server/hono/packages', file)));
const { prisma } = await load('prisma/index.js');
const { createUser } = await load('lib/server-only/user/create-user.js');
const email = 'owner@documenso.invalid';
const password = process.env.INITIAL_PASSWORD;
if (!password || password.length < 26 || password.length > 72) {
  throw new Error('Missing or invalid Umbrel default password');
}

async function provision() {
  const others = await prisma.user.count({
    where: { email: { notIn: ['serviceaccount@documenso.com', 'deleted-account@documenso.com'] } },
  });
  if (others) {
    // Restoring an existing database must never create a second administrator.
    console.log('Existing Documenso accounts found. Skipping first-run provisioning.');
    return;
  }
  const owner = await createUser({ name: 'Local Owner', email, password });
  const team = await prisma.team.findFirst({
    where: { organisation: { ownerUserId: owner.id } },
    select: { id: true },
  });
  if (!team) throw new Error('The local workspace could not be initialized.');
  await prisma.user.update({
    where: { id: owner.id },
    data: { emailVerified: new Date(), roles: ['USER', 'ADMIN'] },
  });
}

await provision();
await prisma.$disconnect();
process.exit(0);

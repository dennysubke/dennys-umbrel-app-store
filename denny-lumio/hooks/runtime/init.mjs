import { prisma } from "./dist/db.js"
import { hashPassword } from "./dist/services/auth.js"

// Create the studio and its owner in a single transaction on a blank database.
// Never recreate a renamed or deleted owner on a subsequent start.
try {
  if (await prisma.tenant.count() === 0) {
    const password = process.env.INITIAL_PASSWORD
    if (!password || password.length < 12) throw new Error("Missing Umbrel password")
    await prisma.tenant.create({
      data: {
        name: "My Studio",
        slug: "default",
        users: { create: {
          name: "Studio Owner",
          email: "admin@lumio.local",
          passwordHash: await hashPassword(password),
          role: "owner",
          status: "active",
        } },
      },
    })
  }
} finally {
  await prisma.$disconnect()
}

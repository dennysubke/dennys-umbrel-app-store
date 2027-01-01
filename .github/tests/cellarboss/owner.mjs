import { auth } from "../utils/auth.js";
export async function seed(db) {
  if (await db.selectFrom("user").select("id").executeTakeFirst()) return;
  const password = process.env.FIRST_ADMIN;
  if (!password || password.length < 8) throw new Error("Missing initial credential");
  await auth.api.createUser({body:{email:"admin@example.org",name:"Cellar Owner",password,role:"admin"}});
}

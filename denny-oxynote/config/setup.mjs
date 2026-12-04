const auth = "http://web:8080/auth-realtime/api/auth";
const origin = new URL(process.env.OXYNOTE_PUBLIC_URL).origin;
const email = "admin@example.com";
const factoryPassword = "oxynote-admin-1234";

function post(path, body, cookie = "") {
  return fetch(auth + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", Origin: origin, Cookie: cookie },
    body: JSON.stringify(body),
    redirect: "error",
    signal: AbortSignal.timeout(15000),
  });
}

function cookies(response) {
  return response.headers.getSetCookie().map((value) => value.split(";", 1)[0]).join("; ");
}

const session = await post("/sign-in/email", { email, password: factoryPassword });
if (session.status === 401 && (await session.json()).code === "INVALID_EMAIL_OR_PASSWORD") {
  // A previous setup or the owner already changed the address or password.
  process.exit(0);
}
if (!session.ok || !cookies(session)) {
  throw new Error("Cannot initialize the Oxynote administrator (HTTP " + session.status + ")");
}

const changed = await post("/change-password", {
  currentPassword: factoryPassword,
  newPassword: process.env.UMBREL_PASSWORD,
  revokeOtherSessions: true,
}, cookies(session));
if (!changed.ok) throw new Error("Administrator password change failed (HTTP " + changed.status + ")");

const signedOut = await post("/sign-out", {}, cookies(changed) || cookies(session));
if (!signedOut.ok) throw new Error("Setup sign-out failed (HTTP " + signedOut.status + ")");

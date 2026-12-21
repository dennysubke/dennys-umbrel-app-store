import assert from "node:assert/strict"
import { randomUUID } from "node:crypto"

const url = process.env.SANDBOX_URL
assert.equal((await fetch(url + "/health")).status, 401)
async function request(path, method, data) {
  const response = await fetch(url + path, {
    method,
    headers: { Authorization: "Bearer " + process.env.SANDBOX_TOKEN, "Content-Type": "application/json" },
    body: data && JSON.stringify(data),
    signal: AbortSignal.timeout(30000)
  })
  assert(response.ok)
  return response.json()
}
const status = await request("/health", "GET")
assert.equal(status.isolation, "user per session")
const session = "/sessions/" + randomUUID()
await request(session, "POST")
try {
  const result = await request(session + "/exec", "POST", {
    command: "python",
    args: ["-c", "import os, openpyxl; assert os.getuid() != 0; openpyxl.Workbook().save('out/probe.xlsx')"]
  })
  assert.equal(result.exitCode, 0, result.stderr)
  const files = await request(session + "/files?dir=out", "GET")
  assert(files.files.some(file => file.path === "out/probe.xlsx" && file.size > 500))
} finally {
  await request(session, "DELETE")
}
console.log("Verified sandbox authentication and spreadsheet creation as a non-root session user")

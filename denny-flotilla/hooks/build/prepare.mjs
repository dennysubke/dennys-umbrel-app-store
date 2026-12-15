import {readFileSync, writeFileSync} from "node:fs"

function edit(file, before, after = "") {
  const input = readFileSync(file, "utf8")
  const output = input.replace(before, after)
  if (input === output) throw new Error(`Unexpected upstream source in ${file}`)
  writeFileSync(file, output)
}

// Use the current Umbrel hostname and port for deep links, signers and invitations.
edit("src/app/core/env.ts", 'env("VITE_PLATFORM_URL")', 'typeof location === "undefined" ? "" : location.origin')
edit(".env", "VITE_PLATFORM_URL=https://app.flotilla.social", "VITE_PLATFORM_URL=/")

// Omit the hosted site's analytics and its script permission.
edit("src/app.html", /    <script\s+defer\s+data-domain="app\.flotilla\.social"\s+src="https:\/\/plausible\.coracle\.social\/js\/script\.manual\.js"><\/script>\n/)
edit("svelte.config.js", '"https://plausible.coracle.social", ')
writeFileSync("src/app/shell/analytics.ts",
  "export const analyticsAvailable = false\nexport const setupAnalytics = () => () => {}\n")

// The Android plugin requires a native build step and is unused on the web.
const layout = "src/routes/+layout.svelte"
edit(layout, '  import {NostrSignerPlugin} from "nostr-signer-capacitor-plugin"\n')
edit(layout, '  import {setNip55Plugin} from "@welshman/signer"\n')
edit(layout, /  if \(Capacitor.getPlatform\(\) === "android"\) {\s+setNip55Plugin\(NostrSignerPlugin\)\s+}\n/)

// Keep read markers in the browser and let people choose their own first space.
edit(layout, "checked, syncChecked, syncCheckedRemote", "checked, syncChecked")
edit(layout, "    unsubscribers.push(syncCheckedRemote())\n")
edit(".env", "VITE_DEFAULT_SPACES=https://support.flotilla.social/", "VITE_DEFAULT_SPACES=")

// Don't request a signed session with the commercial hosting API on the home page.
const home = "src/routes/home/+page.svelte"
edit(home, '  import HomeHosting from "@app/components/HomeHosting.svelte"\n')
edit(home, "PLATFORM_RELAYS, ENABLE_HOSTING", "PLATFORM_RELAYS")
edit(home, /          {:else if ENABLE_HOSTING}\s+<HomeHosting class="@max-3xl:hidden" \/>\n/)

// Leave SQLite open while navigation can still be cancelled.
edit(layout, 'window.addEventListener("beforeunload", closeDatabase)',
  'window.addEventListener("pagehide", event => { if (!event.persisted) closeDatabase() })')

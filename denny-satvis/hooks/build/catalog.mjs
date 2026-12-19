import fs from "node:fs";
import path from "node:path";
import {setTimeout as delay} from "node:timers/promises";
import {diskGroupStore} from "./worker/scripts/diskStore.mjs";
import {refreshGroups, refreshUpstreams} from "./worker/src/gp/refresh.ts";
import {groupsConfig} from "./worker/src/gp/groupsConfig.ts";

const root = "/catalog";
const published = path.join(root, "published");
const staging = path.join(root, "next");
const tables = path.join(root, "tables");
const hour = 3600000;
const index = diskGroupStore(published, tables);
const stage = diskGroupStore(staging, tables);

// Refresh in a private directory. Replace each complete group atomically and
// publish the index last. A failed transfer keeps the previous group's epoch.
async function update() {
  const prior = await index.readIndex();
  const elapsed = Date.now() - Date.parse(prior.updated);
  if (prior.groups.length && elapsed >= 0 && elapsed < 6 * hour) {
    return 6 * hour - elapsed;
  }
  fs.mkdirSync(published, {recursive: true});
  fs.rmSync(staging, {recursive: true, force: true});
  fs.cpSync(published, staging, {recursive: true});
  const stamp = path.join(root, "tables.checked");
  const sinceCheck = Date.now() - (fs.statSync(stamp, {throwIfNoEntry: false})?.mtimeMs ?? 0);
  if (sinceCheck < 0 || sinceCheck >= 24 * hour) {
    await refreshUpstreams(stage, fetch);
    fs.writeFileSync(stamp, "");
  }
  const report = await refreshGroups(groupsConfig, stage, fetch);
  if (!report.written) throw Error("No new orbital data received");
  const snapshot = await stage.readIndex();
  if (!snapshot.groups.some(group => group.count > 0)) throw Error("Empty snapshot");
  for (const {name} of snapshot.groups) {
    const file = name + ".json";
    fs.renameSync(path.join(staging, file), path.join(published, file));
  }
  fs.renameSync(path.join(staging, "index.json"), path.join(published, "index.json"));
  console.log("Published", snapshot.groups.length, "groups at", snapshot.updated);
  return 6 * hour;
}

for (;;) {
  try {
    await delay(await update());
  } catch (error) {
    console.error("Catalog refresh failed. Retrying in an hour.", error.message);
    await delay(hour);
  }
}

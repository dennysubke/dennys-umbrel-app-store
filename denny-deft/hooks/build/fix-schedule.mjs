// SPDX-License-Identifier: AGPL-3.0-only
// Umbrel packaging change, 2026-12-12. Deft preview.168 queues this job even
// when getAppRunRuntime() will always reject it with APP_RUNS_DISABLED.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'

const file = 'apps/api/src/workers/index.ts'
const source = readFileSync(file, 'utf8')
const expected = '851bb1d74eeeb7f43f6d5f04cb3ad048c4515dc29a06ba0fe03ee70fe48bfc55'
if (createHash('sha256').update(source).digest('hex') !== expected) {
  throw new Error('Review the upstream job schedule before applying the Umbrel fix')
}
const key = "  'app-integration-knowledge-repair': 'cron:app-integration-knowledge-repair',"
const guarded = [
  '  // Umbrel, 2026-12-12: schedule integration repair only with App Runs.',
  '  ...(APP_RUNS_ENABLED ? {',
  '  ' + key,
  '  } : {}),',
].join('\n')
writeFileSync(file, source.replace(key, guarded))

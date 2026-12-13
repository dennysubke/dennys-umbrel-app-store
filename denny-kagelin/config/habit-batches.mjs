// SPDX-License-Identifier: AGPL-3.0-only
// Kagelin 1.57.0, 2026-12-13. Remove when the upstream habit repository
// no longer starts a transaction for each entry inside upsertHabitEntries.
// Both pinned images ship the same server bundle. Only adapt that module.
import { createHash } from 'node:crypto'
import { registerHooks } from 'node:module'
import { pathToFileURL } from 'node:url'

const server = pathToFileURL(process.argv[1]).href
const digest = '32d17cc836b8788ec951fd9926edb5b0c2078c7c29b99c685add7516cb97bbae'

registerHooks({
  load(url, context, nextLoad) {
    const loaded = nextLoad(url, context)
    if (url !== server) return loaded

    const code = Buffer.from(loaded.source).toString('utf8')
    if (createHash('sha256').update(code).digest('hex') !== digest) {
      throw new Error('Review the Kagelin habit batch fix before upgrading the server bundle')
    }

    // A standalone check-in still needs its own transaction. During a restore
    // or a rest season, leave commit and rollback to the enclosing batch.
    const source = code
      .replace(
        'upsertHabitEntry(userId, input) {\n      return withImmediateTx(db, () => {',
        'upsertHabitEntry(userId, input) {\n      const save = () => {',
      )
      .replace(
        'return mapHabitEntry(inserted);\n      });\n    },\n    insertHabitEntries',
        'return mapHabitEntry(inserted);\n      };\n      return db.isTransaction ? save() : withImmediateTx(db, save);\n    },\n    insertHabitEntries',
      )
    return { ...loaded, source }
  },
})

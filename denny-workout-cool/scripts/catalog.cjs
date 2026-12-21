'use strict';
// Public domain exercise text only. See README.md for provenance.
const { PrismaClient } = require('@prisma/client');
const entries = JSON.parse(require('node:zlib').gunzipSync(
  require('node:fs').readFileSync(__dirname + '/exercises.json.gz')
));
const escape = s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const db = new PrismaClient();
const map = {
  'middle back': 'BACK', 'lower back': 'BACK', 'e-z curl bar': 'EZ_BAR',
  'exercise ball': 'SWISS_BALL', 'olympic weightlifting': 'WEIGHTLIFTING',
};
const normalize = x => map[x] || x.toUpperCase().replaceAll(' ', '_');
const icons = { BODY_ONLY: 'bodyweight', BARBELL: 'barbell', DUMBBELL: 'dumbbell',
  KETTLEBELLS: 'kettlebell', BANDS: 'band', BENCH: 'bench', WEIGHT_PLATE: 'plate', PULLUP_BAR: 'pull-up-bar' };
function equipment(row) {
  const values = new Set([normalize(row.equipment)]);
  if (/\b(pull[ -]?ups?|chin[ -]?ups?|hanging)\b/i.test(row.name)) {
    values.delete('BODY_ONLY');
    values.add('PULLUP_BAR');
  }
  if (/\bbench\b/i.test(row.name)) values.add('BENCH');
  if (/\bplate\b/i.test(row.name)) values.add('WEIGHT_PLATE');
  return [...values];
}
async function seed(tx) {
  // Protect this older release from accidental multi-account use.
  await tx.$executeRaw`CREATE UNIQUE INDEX IF NOT EXISTS workout_cool_one_account ON "user" ((1))`;
  if (await tx.exercise.count()) return;
  if (entries.length !== 897) throw new Error('Unexpected exercise catalog');
  const names = new Map(), values = new Map(), attrs = [], rows = [];
  function add(exerciseId, key, list) {
    const nameId = 'type-' + key;
    names.set(key, { id: nameId, name: key });
    for (const value of new Set(list)) {
      const id = key + '-' + value;
      values.set(id, { id, attributeNameId: nameId, value });
      attrs.push({ exerciseId, attributeNameId: nameId, attributeValueId: id });
    }
  }
  for (const item of entries) {
    const eq = equipment(item);
    const icon = eq.map(x => icons[x]).find(Boolean) || 'plate';
    const id = 'free-' + item.id;
    const slug = 'free-' + encodeURIComponent(item.id);
    const description = item.instructions.map((s, i) => '<p>' + (i + 1) + '. ' + escape(s) + '</p>').join('');
    const introduction = escape([item.level, item.category, item.equipment].join(' · '));
    rows.push({ id, name: item.name, nameEn: item.name, slug, slugEn: slug,
      introduction, introductionEn: introduction, description, descriptionEn: description,
      fullVideoUrl: '/images/workout-rest.mp4', fullVideoImageUrl: '/images/equipment/' + icon + '.png' });
    add(id, 'EQUIPMENT', eq);
    add(id, 'PRIMARY_MUSCLE', item.primaryMuscles.map(normalize));
    add(id, 'SECONDARY_MUSCLE', item.secondaryMuscles.map(normalize));
    add(id, 'TYPE', [normalize(item.category)]);
    add(id, 'MECHANICS_TYPE', [normalize(item.mechanic)]);
  }
  await tx.exerciseAttributeName.createMany({ data: [...names.values()] });
  await tx.exerciseAttributeValue.createMany({ data: [...values.values()] });
  await tx.exercise.createMany({ data: rows });
  await tx.exerciseAttribute.createMany({ data: attrs });
  console.log('Installed ' + rows.length + ' exercises with ' + attrs.length + ' attributes.');
}
db.$transaction(seed, {timeout: 120000}).catch(error => {
  console.error('Catalog initialization failed:', error.code || error.name);
  process.exitCode = 1;
}).finally(() => db.$disconnect());

/* Run inside the official image, against a synthetic disposable database only. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { promisify } = require('node:util');
const db = require('/src/server/models');
const passwords = require('/src/server/utils/password');
const constants = require('/src/server/utils/constants');
const icons = require('/src/server/config/icons.json');

const mode = process.argv[2];
assert.ok(['seed', 'verify'].includes(mode), 'Expected seed or verify');
assert.equal(process.env.SQLITE_FILE_PATH, '/review-data/gladys-production.db');
const fixturePath = '/review-data/review-fixture.json';
const password = 'Synthetic migration password 2026!';
const historyTime = new Date('2024-01-02T03:04:05.000Z');

async function main() {
  if (mode === 'seed') assert.ok(!fs.existsSync(fixturePath), 'Refusing to overwrite an existing fixture');
  else assert.ok(fs.existsSync(fixturePath), 'Missing pre-upgrade fixture');
  await db.sequelize.query('PRAGMA journal_mode=WAL;');
  await db.umzug.up();
  await db.duckDbCreateTableIfNotExist();
  let fixture;
  if (mode === 'seed') {
    const house = await db.House.create({ name: 'Migration review home', latitude: 53.0, longitude: 8.8 });
    const room = await db.Room.create({ name: 'Migration review room', house_id: house.id });
    const user = await db.User.create({
      firstname: 'Synthetic', lastname: 'Migration', selector: 'review-user',
      email: 'migration@example.invalid', birthdate: '1990-01-01', language: 'en',
      password: await passwords.hash(password), role: constants.USER_ROLE.ADMIN,
      current_house_id: house.id,
    });
    const service = await db.Service.create({ name: 'review-fixture', selector: 'review-fixture', version: '1.0.0' });
    const device = await db.Device.create({
      name: 'Migration review sensor', external_id: 'review:device', service_id: service.id, room_id: room.id,
    });
    const feature = await db.DeviceFeature.create({
      name: 'Migration review temperature', external_id: 'review:temperature', device_id: device.id,
      category: 'temperature-sensor', type: 'decimal', unit: 'celsius',
      read_only: true, has_feedback: false, min: -40, max: 100, last_value: 21.5, keep_history: true,
    });
    const scene = await db.Scene.create({
      name: 'Migration review scene', selector: 'review-scene', icon: icons[0],
      actions: [], triggers: [], active: false,
    });
    const boxes = [[{ type: 'scene', scenes: [scene.selector] }]];
    const dashboard = await db.Dashboard.create({
      name: 'Migration review dashboard', user_id: user.id, type: 'main', visibility: 'private', boxes,
    });
    await db.duckDbInsertState(feature.id, 21.5, historyTime);
    fixture = {
      user: user.id, passwordHash: user.get('password'), house: house.id, room: room.id,
      service: service.id, device: device.id, feature: feature.id, scene: scene.id,
      dashboard: dashboard.id, boxes,
      baselineMigrations: (await db.umzug.executed()).map((item) => item.file),
    };
    fs.writeFileSync(fixturePath, JSON.stringify(fixture), { flag: 'wx', mode: 0o600 });
  } else {
    fixture = JSON.parse(fs.readFileSync(fixturePath, 'utf8'));
    const user = await db.User.findByPk(fixture.user);
    assert.ok(user, 'Existing user was lost');
    assert.equal(user.email, 'migration@example.invalid');
    assert.equal(user.get('password'), fixture.passwordHash, 'Password hash changed');
    assert.equal(await user.comparePassword(password), true, 'Existing password no longer works');
    assert.equal(user.role, constants.USER_ROLE.ADMIN);
    assert.equal(user.current_house_id, fixture.house);
    const room = await db.Room.findByPk(fixture.room);
    assert.equal(room.house_id, fixture.house);
    const device = await db.Device.findByPk(fixture.device);
    assert.equal(device.service_id, fixture.service);
    assert.equal(device.room_id, fixture.room);
    const feature = await db.DeviceFeature.findByPk(fixture.feature);
    assert.equal(feature.device_id, fixture.device);
    assert.equal(feature.last_value, 21.5);
    const scene = await db.Scene.findByPk(fixture.scene);
    assert.equal(scene.name, 'Migration review scene');
    assert.deepEqual(scene.actions, []);
    assert.deepEqual(scene.triggers, []);
    assert.equal(scene.active, false);
    const dashboard = await db.Dashboard.findByPk(fixture.dashboard);
    assert.equal(dashboard.user_id, fixture.user);
    // Read the stored JSON, not a newer model's presentation normalization.
    const [rows] = await db.sequelize.query('SELECT boxes FROM t_dashboard WHERE id = ?', {
      replacements: [fixture.dashboard],
    });
    assert.deepEqual(JSON.parse(rows[0].boxes), fixture.boxes);
    const history = await db.duckDbReadConnectionAllAsync(
      'SELECT value, CAST(epoch_ms(created_at) AS DOUBLE) AS time_ms FROM t_device_feature_state WHERE device_feature_id = ?',
      fixture.feature,
    );
    assert.equal(history.length, 1, 'History was dropped or duplicated');
    assert.equal(history[0].value, 21.5);
    assert.equal(history[0].time_ms, historyTime.getTime());
    const migrationNames = (await db.umzug.executed()).map((item) => item.file);
    assert.ok(migrationNames.length > fixture.baselineMigrations.length, 'Expected newer release migrations');
    assert.equal((await db.umzug.pending()).length, 0, 'Unapplied migrations remain');
    if (fixture.upgradedMigrations) {
      assert.deepEqual(migrationNames, fixture.upgradedMigrations, 'Second startup changed migration history');
    } else {
      fixture.upgradedMigrations = migrationNames;
      fs.writeFileSync(fixturePath, JSON.stringify(fixture), { mode: 0o600 });
    }
  }
  const [integrity] = await db.sequelize.query('PRAGMA integrity_check;');
  assert.deepEqual(integrity, [{ integrity_check: 'ok' }]);
  const [foreignKeys] = await db.sequelize.query('PRAGMA foreign_key_check;');
  assert.deepEqual(foreignKeys, [], 'Broken SQLite foreign keys');
  console.log(`PASS ${mode}: real image migrations, SQLite relations and DuckDB history`);
}

async function close() {
  await db.sequelize.close();
  if (typeof db.duckDbClose === 'function') {
    await db.duckDbClose();
  } else {
    await promisify(db.duckDbReadConnection.close).call(db.duckDbReadConnection);
    await promisify(db.duckDbWriteConnection.close).call(db.duckDbWriteConnection);
    await promisify(db.duckDb.close).call(db.duckDb);
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; })
  .finally(close).catch((error) => { console.error(error); process.exitCode = 1; });

const fs = require('node:fs');
const path = require('node:path');
const { createHmac, randomUUID } = require('node:crypto');
const { isIP } = require('node:net');
const bcrypt = require('bcrypt');
const Database = require('better-sqlite3');
const { SqliteDatabaseClient } = require('./dist/src/backend/clients/database/SqliteDatabaseClient');
const { DDBClient } = require('./dist/src/backend/clients/dynamodb/DDBClient');
const { EventClient } = require('./dist/src/backend/clients/event/EventClient');
const { RedisClient } = require('./dist/src/backend/clients/redis/RedisClient');
const { SystemKVStore } = require('./dist/src/backend/stores/systemKv/SystemKVStore');
const { UserStore } = require('./dist/src/backend/stores/user/UserStore');
const { GroupStore } = require('./dist/src/backend/stores/group/GroupStore');
const { provisionUser } = require('./dist/src/backend/util/userProvisioning');
const { ADMIN_GROUP_UID } = require('./dist/src/backend/services/selfhosted/DefaultUserService');

const state = '/var/puter';
const database = path.join(state, 'puter.sqlite');
const seed = process.env.PUTER_SEED;
const password = process.env.PUTER_PASSWORD;
function writeAtomic(file, contents, mode) {
    const temporary = `${file}.new`;
    fs.writeFileSync(temporary, contents, { mode });
    fs.renameSync(temporary, file);
}

function previousConfig() {
    for (const name of ['config.json', 'config.json5']) {
        const filename = path.join('/etc/puter', name);
        if (fs.existsSync(filename)) return require('json5').parse(fs.readFileSync(filename, 'utf8'));
    }
    return {};
}

function publicUrl(previous) {
    let address = process.env.PUTER_PUBLIC_URL?.trim();
    if (!address && previous.domain && !['umbrel.local', 'puter.localhost'].includes(previous.domain)) {
        const port = previous.pub_port ?? (Number(previous.http_port) || process.env.PUTER_PUBLIC_PORT);
        address = `${previous.protocol || 'https'}://${previous.domain}:${port}`;
    }
    address ||= `https://${process.env.PUTER_DEVICE_HOST}:${process.env.PUTER_PUBLIC_PORT}`;
    const url = new URL(address);
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password ||
        url.pathname !== '/' || url.search || url.hash || !/^[a-z0-9.:[\]-]+$/i.test(url.hostname)) {
        throw new Error('PUTER_PUBLIC_URL must be an HTTP or HTTPS origin without a path.');
    }
    return url;
}

function oldDatabase(config) {
    const old = config.services?.database;
    if (old?.engine && old.engine !== 'sqlite') throw new Error('The previous configuration uses an external database. Export it before upgrading.');
    const dbPath = old?.path ?? 'puter-database.sqlite';
    const absolute = path.resolve(state, dbPath);
    if (!absolute.startsWith(`${state}/`)) throw new Error('The previous SQLite file is outside the Puter data directory.');
    const source = path.join('/legacy', path.relative(state, absolute));
    if (!fs.existsSync(source) && fs.existsSync('/legacy/storage') && fs.readdirSync('/legacy/storage').length) {
        throw new Error('The configured SQLite file is missing while legacy files exist.');
    }
    return source;
}

async function importKeyValues(config, clients, filename) {
    // v2.5 stored per-user and per-app keys in SQLite. Current Puter uses DynamoDB.
    const sqlite = new Database(filename, { readonly: true });
    try {
        const values = sqlite.prepare('SELECT u.id, u.uuid, u.username, kv.app, kv.kkey, kv.value FROM kv JOIN user u ON u.id = kv.user_id ORDER BY kv.id');
        clients.dynamo = new DDBClient(config);
        const kv = new SystemKVStore(config, clients);
        await kv.onServerStart();
        for (const row of values.iterate()) {
            const appUuid = row.app === 'global' || row.app === null ? undefined : row.app;
            // Legacy Puter kept its bootstrap credential in an ordinary app key.
            if (row.username === 'admin' && !appUuid && row.kkey === 'tmp_password') continue;
            await kv.set({ key: row.kkey, value: JSON.parse(row.value) },
                { actor: { user: { id: row.id, uuid: row.uuid } }, appUuid });
        }
        await kv.onServerPrepareShutdown();
    } finally { sqlite.close(); }
}

async function initializeDatabase(config, previous) {
    if (fs.existsSync(database)) return;
    const source = oldDatabase(previous);
    const legacy = fs.existsSync(source);
    const staging = fs.mkdtempSync(`${state}/.upgrade-`);
    const file = path.join(staging, 'puter.sqlite');
    try {
        if (legacy) {
            const original = new Database(source, { readonly: true, fileMustExist: true });
            try { await original.backup(file); } finally { original.close(); }
        }
        // Upstream runs its versioned schema changes outside a single transaction.
        // Only publish the copy after every migration and bootstrap step succeeds.
        const db = new SqliteDatabaseClient({ ...config, database: { engine: 'sqlite', path: file } });
        const clients = { db, event: new EventClient(config), redis: new RedisClient({ redis: { useMock: true } }) };
        try {
            await db.onServerStart();
            const userStore = new UserStore(config, clients);
            if (!(await userStore.getByUsername('admin'))) {
                const admin = await provisionUser({ db, userStore, groupStore: new GroupStore(config, clients) }, {
                    username: 'admin', uuid: randomUUID(), password: await bcrypt.hash(password, 10),
                    email: null, free_storage: 10 * 1024 ** 3, requires_email_confirmation: false,
                }, ADMIN_GROUP_UID);
                const group = await db.read('SELECT 1 FROM jct_user_group j JOIN `group` g ON g.id = j.group_id WHERE j.user_id = ? AND g.uid = ?', [admin.id, ADMIN_GROUP_UID]);
                if (!admin.trash_uuid || !group.length) throw new Error('Could not provision the Puter administrator.');
            }
            if (legacy) await importKeyValues(config, clients, file);
        } finally {
            db.onServerShutdown();
            await clients.redis.onServerShutdown();
        }
        fs.renameSync(file, database);
        console.log(legacy ? 'Upgraded a copy of the previous Puter database.' : 'Initialized the Puter database.');
    } finally { fs.rmSync(staging, { recursive: true, force: true }); }
}

async function setup() {
    if (!seed || !password) throw new Error('Umbrel app credentials are missing.');
    const previous = previousConfig();
    const url = publicUrl(previous);
    const domain = isIP(url.hostname.replace(/^\[|\]$/g, '')) ? 'puter.internal' : url.hostname;
    const key = name => createHmac('sha256', seed).update(`puter/${name}`).digest('hex');
    const config = {
        env: 'prod', domain, protocol: url.protocol.slice(0, -1), port: 4100,
        pub_port: Number(url.port || (url.protocol === 'https:' ? 443 : 80)), origin: url.origin,
        api_base_url: url.origin, gui_puterjs_bundle: '/sdk/puter.js', gui_params: { disable_temp_users: true },
        allow_all_host_values: false, allow_no_host_header: false, trust_proxy: 2,
        cookie_name: 'denny_puter_session', jwt_secret_v2: key('jwt'), url_signature_secret: key('urls'),
        static_hosting_domain: `site.${domain}`, static_hosting_domain_alt: `host.${domain}`,
        private_app_hosting_domain: `app.${domain}`, private_app_hosting_domain_alt: `dev.${domain}`,
        redis: { startupNodes: [{ host: 'valkey', port: 6379 }], tls: false },
        database: { engine: 'sqlite', path: database }, dynamo: { path: `${state}/dynamo` },
        s3: { s3Config: { endpoint: 'http://storage:9000', publicEndpoint: url.origin,
            accessKeyId: 'puter-storage', secretAccessKey: seed, region: 'us-east-1', forcePathStyle: true } },
        s3_bucket: 'puter-local', s3_region: 'us-east-1', providers: { ollama: { enabled: false } },
        meteringEnforcement: { subscriptions: false },
    };
    const gateway = fs.readFileSync('/opt/puter/umbrel-gateway.conf', 'utf8')
        .replaceAll('@PUBLIC_HOST@', url.hostname).replaceAll('@DOMAIN@', domain).replaceAll('@SCHEME@', config.protocol)
        .replaceAll('@ORIGIN@', url.origin).replaceAll('@AUTHORITY@', url.host);
    await initializeDatabase(config, previous);
    writeAtomic(`${state}/runtime.json`, JSON.stringify(config, null, 2), 0o600);
    writeAtomic(`${state}/gateway/default.conf`, gateway, 0o644);
}

setup().catch(error => { console.error(error); process.exitCode = 1; });

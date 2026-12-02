const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {public: {origin, sandboxOrigin}} = require('./infra.js');

// CryptPad 2026.10 can wait for its own HTTP worker when broadcasting the first
// decrees during startup. Persist the same records before the workers connect.
const journal = 'data/decrees/decree.ndjson';
fs.mkdirSync(path.dirname(journal), {recursive: true, mode: 0o700});
const history = fs.existsSync(journal) ? fs.readFileSync(journal, 'utf8') : '';
const commands = new Set(history.split('\n').filter(line => line.trim()).map(line => JSON.parse(line)[0]));
const initial = [];
if (!commands.has('SET_BEARER_SECRET')) {
  initial.push(['SET_BEARER_SECRET', [crypto.randomBytes(32).toString('base64')], 'INTERNAL', Date.now()]);
}
if (!commands.has('ADD_ADMIN_KEY') && !commands.has('ADD_INSTALL_TOKEN')) {
  initial.push(['ADD_INSTALL_TOKEN', [crypto.randomBytes(32).toString('hex')], '', Date.now()]);
}
if (initial.length) {
  const prefix = history && !history.endsWith('\n') ? '\n' : '';
  fs.appendFileSync(journal, prefix + initial.map(entry => JSON.stringify(entry) + '\n').join(''), {mode: 0o600, flush: true});
}

// Only the upstream customize directory is served publicly. Put migration state in private app data.
const legacy = '/umbrel/legacy-customize';
const migrated = 'data/.umbrel-customize-migrated';
if (!fs.existsSync(migrated)) {
  if (fs.existsSync(legacy)) {
    fs.cpSync(legacy, 'customize', {
      recursive: true, force: false,
      filter(source) {
        const stat = fs.lstatSync(source);
        if (stat.isDirectory()) return true;
        if (!stat.isFile()) return false;
        if (source !== path.join(legacy, 'application_config.js')) return true;
        // The stock preview file referenced an undefined global and never exported an AMD module.
        const digest = crypto.createHash('sha256').update(fs.readFileSync(source)).digest('hex');
        return digest !== 'a846f4469ee77e556373c25017b6bfd2f304283e02a7d7b552ae99b2f5d32841';
      },
    });
  }
  fs.writeFileSync(migrated, '1\n');
}

const appConfig = 'customize/application_config.js';
if (!fs.existsSync(appConfig)) {
  // Changing the login salt breaks existing accounts. Stock accounts without a customization used the empty salt.
  const hasAccounts = fs.readdirSync('block', {withFileTypes: true}).some(entry => entry.isDirectory() && !entry.name.startsWith('.'));
  const salt = hasAccounts ? '' : crypto.randomBytes(32).toString('hex');
  const template = fs.readFileSync('customize.dist/application_config.js', 'utf8');
  const marker = 'return AppConfig;';
  if (!template.includes(marker)) throw new Error('Unrecognized upstream application config template');
  fs.writeFileSync(`${appConfig}.tmp`, template.replace(marker, `AppConfig.loginSalt = ${JSON.stringify(salt)};\n    ${marker}`));
  fs.renameSync(`${appConfig}.tmp`, appConfig);
}

// The Umbrel tile also works when the dashboard was opened by IP or a custom hostname.
const target = `${origin}/`.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;');
fs.mkdirSync('customize/www', {recursive: true});
fs.writeFileSync('customize/www/umbrel-open.html', `<!doctype html><html lang="en"><meta charset="utf-8"><title>Open CryptPad</title><meta http-equiv="refresh" content="0;url=${target}"><a href="${target}">Open CryptPad</a></html>\n`);

// Expose the packaged browser adapter through CryptPad's static customization directory.
// Keep an operator's existing override and the original Node.js module in the image.
const browserAdapter = 'customize/www/common/store-interface.js';
fs.mkdirSync(path.dirname(browserAdapter), {recursive: true});
// The built-in LAN gateway uses Umbrel's local CA. Chrome can load both pages
// while a background worker is unable to establish the drive connection.
const canonicalHost = host => host.toLowerCase().replace(/\.$/, '');
const gatewayHosts = [process.env.UMBREL_MAIN_HOST, process.env.UMBREL_SANDBOX_HOST].filter(Boolean).map(canonicalHost);
const useTabForDrive = [origin, sandboxOrigin].some(url => gatewayHosts.includes(canonicalHost(new URL(url).hostname)));
fs.writeFileSync('customize/www/common/umbrel-store-settings.js', `define({useTabForDrive: ${useTabForDrive}});\n`);
try {
  fs.symlinkSync(path.relative(path.dirname(browserAdapter), 'config/browser-store.js'), browserAdapter);
} catch (error) {
  if (error.code !== 'EEXIST') throw error;
}

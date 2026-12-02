const defaults = require('../config.local/infra.example.js');

function origin(value) {
  const url = new URL(value);
  if (url.protocol !== 'https:' || url.username || url.password || url.pathname !== '/' || url.search || url.hash) {
    throw new Error('Enter a complete HTTPS origin without a path, credentials, query or fragment.');
  }
  return url.origin;
}

const env = process.env;
const port = env.UMBREL_APP_PORT;
const main = origin(env.CRYPTPAD_MAIN_URL || `https://${env.UMBREL_MAIN_HOST}:${port}`);
const sandbox = origin(env.CRYPTPAD_SANDBOX_URL || `https://${env.UMBREL_SANDBOX_HOST}:${port}`);
if (new URL(main).hostname === new URL(sandbox).hostname) {
  throw new Error('CryptPad needs different hostnames for the main and sandbox origins.');
}

module.exports = {
  public: {...defaults.public, httpHost: '0.0.0.0', origin: main, sandboxOrigin: sandbox},
  front: [defaults.front[0]],
  core: [defaults.core[0]],
  storage: [defaults.storage[0]],
};

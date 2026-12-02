// Start the same three processes as the upstream image with a same-origin API for LAN browsers.
const { existsSync } = require('node:fs')

if (existsSync('/config/postiz.env')) process.loadEnvFile('/config/postiz.env')
const url = new URL(process.env.POSTIZ_PUBLIC_URL || process.env.POSTIZ_LAN_URL)
if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password ||
    url.pathname !== '/' || url.search || url.hash) {
  throw new Error('POSTIZ_PUBLIC_URL must be an HTTP or HTTPS origin, such as https://postiz.example.com')
}

const api = url.origin + '/api'
const common = {
  ...process.env,
  MAIN_URL: url.origin,
  FRONTEND_URL: url.origin,
  NEXT_PUBLIC_BACKEND_URL: api,
  BACKEND_URL: process.env.BACKEND_INTERNAL_URL,
  NOT_SECURED: url.protocol === 'http:' ? 'true' : '',
  DISABLE_REGISTRATION: process.env.DISABLE_REGISTRATION || 'true',
}

module.exports = {
  apps: ['backend', 'orchestrator', 'frontend'].map(name => ({
    name,
    cwd: '/app/apps/' + name,
    script: 'pnpm',
    args: 'start',
    interpreter: 'none',
    env: name === 'frontend' && !process.env.POSTIZ_PUBLIC_URL
      ? { ...common, NEXT_PUBLIC_BACKEND_URL: '/api' }
      : common,
  })),
}

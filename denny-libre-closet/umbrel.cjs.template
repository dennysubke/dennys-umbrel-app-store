'use strict'

// Libre Closet initializes web-push even in single-wardrobe mode, where
// subscriptions are disabled. Keep the example keys out of the running app.
const vapid = require('web-push').generateVAPIDKeys()
process.env.PUBLIC_VAPID_KEY = vapid.publicKey
process.env.PRIVATE_VAPID_KEY = vapid.privateKey

// In 0.6.0 the default logger copies HTTP headers (including cookies) and
// query strings (including coordinates) to stdout and an unbounded app.log.
// Configure the Nest logger before the application module is loaded.
const { LoggerModule } = require('nestjs-pino')
LoggerModule.forRootAsync = () => LoggerModule.forRoot({
  pinoHttp: {
    level: 'warn',
    autoLogging: false,
    quietReqLogger: true,
    quietResLogger: true,
    redact: { paths: ['req', 'res', 'request', 'response'], remove: true },
  },
})

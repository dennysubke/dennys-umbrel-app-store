const {readFileSync} = require('node:fs')
const origin = require('./origin.cjs')

// Extend the pinned image's configuration so uploads keep all upstream response headers and MIME restrictions.
const upstream = readFileSync('/etc/nginx/nginx.conf', 'utf8')
function after(config, marker, addition) {
  if (config.split(marker).length !== 2) throw new Error('Unexpected Postiz nginx configuration at ' + marker)
  return config.replace(marker, () => marker + '\n' + addition)
}

// The frontend, API and cookies always share one host, even when opened by LAN IP or a short hostname.
let config = after(upstream, 'http {', `
    proxy_cookie_domain ~.+ $host;
    map $host $postiz_onion_secure { default ""; ~*\\.onion$ nosecure; }
    map $host $postiz_onion_samesite { default ""; ~*\\.onion$ samesite=lax; }
    proxy_cookie_flags ~^(auth|showorg|impersonate|oauth_state|org)$ $postiz_onion_secure $postiz_onion_samesite;`)

if (origin.protocol === 'https:') {
  // Only LAN navigations without TLS get the small bootstrap. A browser behind an HTTPS tunnel
  // knows its real scheme even when the last hop into Umbrel uses plain HTTP.
  config = after(config, 'http {', `
    map $http_x_forwarded_proto $postiz_bootstrap {
        default "";
        http '<script src="/umbrel-https.js"></script>';
    }
    map $postiz_bootstrap $postiz_accept_encoding {
        "" $http_accept_encoding;
        default "";
    }`)
  config = after(config, 'server_name _;', `
        location = /umbrel-https.js {
            alias /opt/umbrel/umbrel-https.js;
            default_type application/javascript;
        }`)
  config = after(config, 'location / {', `
            proxy_set_header Accept-Encoding $postiz_accept_encoding;
            sub_filter '<head>' '<head>$postiz_bootstrap';`)
}
process.stdout.write(config)

set -eu
umask 022
cp -R /usr/share/nginx/html/. /client/
find /client -type f \( -name '*.js' -o -name '*.css' \) -exec sed -i -e "s|BL_API_ENDPOINT|${SITE}/|g" -e 's/BL_GOOGLE_ID//g;s/BL_OIDC_CLIENT_ID//g;s/BL_OIDC_AUTHORITY//g;s/BL_ALLOW_REGISTRATION/false/g;s/BL_ALLOW_MANUAL_LOGIN/true/g;s/BL_DEMO_MODE/false/g;s/BL_SINGLE_USER_MODE/false/g;s/BL_CHECK_UPDATES/false/g' '{}' +
test -s /client/index.html

#!/bin/sh
set -eu
# The web container also joins Umbrel's shared network, where another app may be named backend.
sed -i 's|http://backend:8000|http://denny-thingport-api:8000|g' /etc/nginx/conf.d/default.conf

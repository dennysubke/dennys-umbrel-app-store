#!/bin/bash
set -eu
# Both private bridges can carry Umbrel HTTPS ingress.
# Do not let the bootstrap logger print the single-use setup token.
exec /entrypoint.sh '--Serilog:MinimumLevel:Override:K7.Server.Infrastructure.Database.Context.Data.ApplicationDbContextInitializer=Error' "$@"

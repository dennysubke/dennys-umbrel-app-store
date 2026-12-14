# Upstream's pre-built 0.40.2 image only supports amd64. Build the locked
# community release on the target architecture, including its native modules.
FROM elixir:1.20-otp-29-alpine@sha256:da8621e5edd617ecad6332810fe4125d6a2c5e3efca0d4aef5183f5fb9f19532 AS base
RUN apk add --no-cache openssl ca-certificates libstdc++

FROM base AS build
WORKDIR /src
ENV MIX_ENV=prod ERL_FLAGS="+S 2:2" MAKEFLAGS="-j2" HEX_HTTP_TIMEOUT=120
RUN apk add --no-cache git npm build-base cmake && \
    git config --global url."https://github.com/".insteadOf ssh://git@github.com/ && \
    mix local.hex --force && mix local.rebar --force
ADD --checksum=sha256:6bae2b4fea38f9cab37884d3a93edd363a356003dddc2868d396764133b437dd https://codeload.github.com/pentacent/keila/tar.gz/d5f83d32bb0141265490755e893111d9fd3e9e1b /tmp/keila.tar.gz
# Backport only the LiveView 1.1.35 lock entry from pentacent/keila@2d630d1.
COPY liveview.lock /tmp/liveview.lock
RUN tar xzf /tmp/keila.tar.gz --strip-components=1 && \
    sed -i -e '/^  "phoenix_live_view": {/r /tmp/liveview.lock' -e '/^  "phoenix_live_view": {/d' mix.lock && \
    echo "b051162069c3911506c08f4391311b2e048bdf3786f85755cb00cd3628be4e7b  mix.lock" | sha256sum -c - && \
    mix deps.get --only prod --check-locked && mix deps.compile
# TLS terminates at the Umbrel proxy. Keep the cookie secure on the HTTP
# hop to Phoenix, and point readers to the corresponding build sources.
RUN sed -i '/key: "_keila_key",/a\    secure: true, same_site: "Lax",' lib/keila_web/endpoint.ex && \
    sed -i '/>GitHub<\/a>/a\            <a class="block hover:underline" href="https://github.com/dennysubke/dennys-umbrel-app-store/tree/master/denny-keila">Umbrel package source</a>' lib/keila_web/templates/layout/_footer.html.heex && \
    npm ci --prefix assets --no-audit --no-fund && \
    mix deps.clean mime --build && mix assets.deploy && mix release

FROM base AS web
WORKDIR /opt/app
ENV HOME=/tmp RELEASE_TMP=/tmp/keila RELEASE_DISTRIBUTION=none ERL_CRASH_DUMP=/dev/null
COPY --from=build /src/_build/prod/rel/keila/ ./
COPY start.sh /opt/start.sh
USER 1000:1000
ENTRYPOINT ["/bin/sh", "/opt/start.sh"]

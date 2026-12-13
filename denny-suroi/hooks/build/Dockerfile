FROM alpine:3.23@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2 AS source
RUN apk add --no-cache patch
WORKDIR /src
# HasangerGames/suroi 0.30.5, the versioned upstream commit.
ADD --checksum=sha256:5ff66beba5e9609b5d89ca4c61a81c612386eb320b3f913f29d84536c12b16a0 https://codeload.github.com/HasangerGames/suroi/tar.gz/f16349372e19e80d697f888af8b57e7ef70beb9e /tmp/source.tar.gz
COPY local.patch /tmp/
RUN tar -xzf /tmp/source.tar.gz --strip-components=1 && \
    patch --batch --fuzz=0 -p1 < /tmp/local.patch && rm server/config.example.json
COPY config.ts server/src/utils/
COPY image-spritesheet-plugin.ts client/vite/plugins/

FROM oven/bun:1.3.14-debian@sha256:9dba1a1b43ce28c9d7931bfc4eb00feb63b0114720a0277a8f939ae4dfc9db6f AS dependencies
WORKDIR /src
COPY --from=source /src/ ./
# Do not run spritesheetc's platform-specific installer or other package scripts.
RUN bun install --ignore-scripts --frozen-lockfile && test -f node_modules/croner/package.json

FROM oven/bun:1.3.14-slim@sha256:d56a2534ffd262e92c12fd3249d3924d296d97086da773f821d7d0477435ea04 AS game
WORKDIR /app
COPY --from=source /src/package.json /src/LICENSE ./
COPY --from=source /src/common ./common
COPY --from=source /src/server ./server
COPY --from=dependencies /src/node_modules/croner ./node_modules/croner
WORKDIR /app/server
ENV NODE_ENV=production
USER 1000:1000
ENTRYPOINT ["bun", "--no-install", "src/server.ts"]

FROM dependencies AS client
WORKDIR /atlas
COPY atlas/ ./
RUN bun install --ignore-scripts --frozen-lockfile
WORKDIR /src/client
ENV GOMAXPROCS=2
# Separate the two passes to limit peak memory during installation.
RUN bun /atlas/pack.mjs low && bun /atlas/pack.mjs high && \
    bun build:client && test -s dist/index.html && rm -f dist/scripts/*.map

FROM caddy:2.11.7-alpine@sha256:e70b164da81ef698b3ad19af799ea6086ce6d9e48ed4079eb9fe26f6fbf14ee5 AS web
COPY --from=client /src/client/dist/ /srv/
COPY --from=source /src/LICENSE /srv/LICENSE.txt
COPY Caddyfile /etc/caddy/Caddyfile
USER 1000:1000

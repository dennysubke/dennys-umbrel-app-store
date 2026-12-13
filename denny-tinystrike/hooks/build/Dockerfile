FROM node:24.24.0-alpine@sha256:0b019592717d952c939500c73f855a8441f7b6d0b9ad4b4cdcaf086c7de477c4 AS base

FROM base AS build
WORKDIR /src
ADD --checksum=sha256:b949ef6eab46c72b4a61da80f2e293ffc82e044916d2a6e026dbea92b5991a3b https://codeload.github.com/guyz/tinystrike/tar.gz/04db555c4fc9f43fef3325c37930ad97a0c27aa3 /tmp/source.tar.gz
RUN tar -xzf /tmp/source.tar.gz --strip-components=1 --exclude='*.mp4' && \
    npm ci --omit=dev --ignore-scripts --no-audit --no-fund && \
    node tools/build-pages.mjs

# Serve only the validated browser build. Keep the server and its data outside it.
RUN sed -i "s|new URL('.', import.meta.url)|new URL('./public/', import.meta.url)|" server.mjs && \
    grep -Fq "new URL('./public/', import.meta.url)" server.mjs

FROM base
WORKDIR /app
COPY --from=build /src/dist/tinystrike/ ./public/
COPY --from=build /src/LICENSE /src/ASSETS.md ./public/
COPY --from=build /src/src/gfx/LICENSE ./public/src/gfx/LICENSE
COPY --from=build /src/package.json /src/server.mjs ./
COPY --from=build /src/node_modules/ws/ ./node_modules/ws/
COPY --from=build /src/src/player/profile.js ./src/player/
COPY --from=build /src/src/shared/*.mjs ./src/shared/
COPY --from=build /src/src/server/leaderboard.mjs ./src/server/
ENV NODE_ENV=production
USER 1000:1000
CMD ["node", "server.mjs"]

# Satvis web 1.0.0 at efa82804. Both targets build natively on Umbrel.
FROM node:24.24.0-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS node
WORKDIR /app

FROM node AS source
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL --retry 4 https://codeload.github.com/Flowm/satvis/tar.gz/efa8280485522898b9a0c78730db54ef781d06fa -o /tmp/app.tgz \
    && echo '9c8af64d6b6e5d177c5b300248e1ba7d8fd7ebdd7bf6412aec4fa0c098ffc671  /tmp/app.tgz' | sha256sum -c - \
    && tar xzf /tmp/app.tgz --strip-components=1 && rm /tmp/app.tgz \
    && curl -fsSL --retry 4 https://codeload.github.com/Flowm/satvis-3d-models/tar.gz/31ca896dcd278f4778ff8e06f0948834bcac2c58 -o /tmp/models.tgz \
    && echo '1c8ce3c6c532a5ed6e8c221cc2dd51daf65e00aaab98759e9d4b47cfc0448897  /tmp/models.tgz' | sha256sum -c - \
    && mkdir -p data/models && tar xzf /tmp/models.tgz --strip-components=1 -C data/models && rm /tmp/models.tgz
# Assets and dependency downloads can run in parallel.
FROM source AS assets
COPY fetch-lfs.sh /tmp/
RUN sh /tmp/fetch-lfs.sh
COPY stars.sh stars.sha256 /tmp/
RUN sh /tmp/stars.sh
RUN curl -fsSL --retry 4 https://codeload.github.com/Flowm/cesium-assets/tar.gz/e5d7f66e81cb6a62a8f4dc6b0df6e707c2ea4c45 -o /tmp/earth.tgz \
    && echo '1e304b57e47f006d8726bb97878d2336a78144fffbdcd3879277b40bd31d2173  /tmp/earth.tgz' | sha256sum -c - \
    && mkdir /earth && tar xzf /tmp/earth.tgz --strip-components=1 -C /earth && rm /tmp/earth.tgz

FROM source AS configured
ENV CI=true
RUN npm install -g --no-audit --no-fund pnpm@12.28.0 \
    && pnpm install --frozen-lockfile --network-concurrency=10
# Both copies of the featured sky link should work without optional star maps.
RUN sed -i 's/stars: DeepStar2K/stars: Tycho1K/' worker/src/config/satvis.core.yaml \
    && sed -i 's/stars=DeepStar2K/stars=Tycho1K/' about.html \
    && pnpm --filter satvis-worker generate-groups

FROM configured AS build
COPY --from=assets /app/public/ public/
COPY --from=assets /app/data/starmap/ data/starmap/
COPY --from=assets /app/data/models/public/ data/models/public/
COPY --from=assets /earth/imagery/NaturalEarthII/ /earth/
COPY tiles.cjs ./
COPY ion.ts src/config/
ENV BUILD_SHA=efa82804 VITE_POSTHOG_KEY="" RAYON_NUM_THREADS=2
RUN node tiles.cjs /earth && pnpm build && pnpm test:build \
    && find dist -type f -name '*.map' -delete \
    && cp LICENSE dist/licences/satvis.txt \
    && cp data/models/LICENSE dist/licences/models.txt \
    && cp data/models/models.yaml dist/licences/models.yaml

# The upstream static export path uses native Node type stripping. No
# node_modules, Worker credentials or management listeners at runtime.
FROM node AS catalog
COPY --from=configured /app/worker/src/ worker/src/
COPY --from=configured /app/worker/scripts/diskStore.mjs worker/scripts/
COPY --from=configured /app/worker/package.json worker/
COPY --from=configured /app/LICENSE ./
COPY catalog.mjs ./
USER 1000:1000
CMD ["node", "catalog.mjs"]

FROM caddy:2.11.9@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7 AS web
COPY --from=build /app/dist/ /srv/
COPY starting.html /srv/
COPY Caddyfile /etc/caddy/Caddyfile
USER 1000:1000
CMD ["caddy", "run", "--adapter", "caddyfile", "--config", "/etc/caddy/Caddyfile"]

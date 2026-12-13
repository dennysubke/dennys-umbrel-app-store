FROM oven/bun:1.3.14-debian@sha256:9dba1a1b43ce28c9d7931bfc4eb00feb63b0114720a0277a8f939ae4dfc9db6f AS bun
FROM node:24.22.0-bookworm-slim@sha256:91acba91b842bec0bf7ea6f5e09c644c7ccad72c4996ed9616d861d1c7cd60d4 AS build
COPY --from=bun /usr/local/bin/bun /usr/local/bin/bun
WORKDIR /work
COPY package.json bun.lock ./
RUN bun install --ignore-scripts --frozen-lockfile

# The final OpenCut Classic revision. No Next.js server, cloud credentials or analytics.
ADD --checksum=sha256:d08e7e11b21142be4bdf88b8dc8e61524f43304b5c8c21c3abbad1bc1fcd2533 https://codeload.github.com/OpenCut-app/opencut-classic/tar.gz/cf5e79e919144200294fb9fed22a222592a0aeea /tmp/source.tar.gz
RUN mkdir /source && tar -xzf /tmp/source.tar.gz -C /source --strip-components=1 && \
    cp -R /source/apps/web/src /source/apps/web/public /source/apps/web/tsconfig.json /source/apps/web/postcss.config.mjs . && \
    cp /source/LICENSE public/LICENSE.txt && cp node_modules/@fontsource-variable/inter/LICENSE public/Inter-LICENSE.txt
COPY *.mjs *.ts *.tsx *.css index.html ./
ENV GOMAXPROCS=2 RAYON_NUM_THREADS=2 NODE_OPTIONS=--max-old-space-size=2048
RUN --network=none node prepare.mjs && node node_modules/vite/bin/vite.js build && \
    test -s dist/index.html && test -s dist/assets/opencut_wasm_bg-*.wasm

FROM nginx:1.30.8-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 AS web
COPY --from=build /work/dist/ /srv/
COPY nginx.conf /etc/nginx/nginx.conf
USER 101:101
ENTRYPOINT ["nginx", "-g", "daemon off;"]

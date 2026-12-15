FROM scratch AS pnpm-amd64
ADD --checksum=sha256:402f7045b1e0587acb1542f18d38afbccb6babf3c7451394e6fb3d9f0160c6ca https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-12.15.0.tgz /native.tgz
FROM scratch AS pnpm-arm64
ADD --checksum=sha256:8117d65f28e627e949d5fc65d63342266326826a56fa374317bf13fe1166a50e https://registry.npmjs.org/@pnpm/exe.linux-arm64/-/exe.linux-arm64-12.15.0.tgz /native.tgz
FROM pnpm-${TARGETARCH} AS native

FROM node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS build
WORKDIR /work
ADD --checksum=sha256:f5173f6127cc505cdb36ec17719fe54a8511c6fd8560c7ceb4bf7c73e3b4458b https://registry.npmjs.org/pnpm/-/pnpm-12.15.0.tgz /tmp/pnpm.tgz
COPY --from=native /native.tgz /tmp/native.tgz
RUN mkdir /opt/pnpm && tar xzf /tmp/pnpm.tgz -C /opt/pnpm --strip-components=1 && \
    tar xzf /tmp/native.tgz -C /opt/pnpm --strip-components=1 package/pnpm && \
    chmod +x /opt/pnpm/pnpm && test "$(/opt/pnpm/pnpm --version)" = 12.15.0
ADD --checksum=sha256:5871c2192131e3cbd0364c03f474b021561875fed44718b797af209e71c819f6 https://codeload.github.com/coracle-social/flotilla/tar.gz/dcebecda5edf24847698dfef6211cd019096b234 /tmp/flotilla.tgz
RUN tar xzf /tmp/flotilla.tgz --strip-components=1 && \
    /opt/pnpm/pnpm install --frozen-lockfile --ignore-scripts && \
    rm -rf /root/.local/share/pnpm/store /root/.cache/pnpm
COPY prepare.mjs ./
ENV VITE_BUILD_HASH=dcebecd NODE_OPTIONS=--max-old-space-size=2304 npm_config_offline=true
RUN --network=none node prepare.mjs && bash scripts/build/web.sh && \
    cp LICENSE build/LICENSE.txt && cp build/pwa-192x192.png build/icon.png && \
    test -s build/manifest.webmanifest && test -s build/_app/immutable/workers/assets/sqlite3-*.wasm && \
    ! grep -rE 'plausible\.coracle\.social|app\.flotilla\.social' build && chmod -R a+rX build

FROM nginx:1.30.8-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 AS web
COPY --from=build /work/build/ /srv/
COPY nginx.conf /etc/nginx/nginx.conf
USER 101:101
ENTRYPOINT ["nginx", "-g", "daemon off;"]

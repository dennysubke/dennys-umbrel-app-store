FROM node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS source
WORKDIR /src
ADD --checksum=sha256:9d0ebfc518ac3df708b3197964fd6c094343dcf35e87da636de58e38959486c6 https://codeload.github.com/flox1an/nostube/tar.gz/3ca25470984bfeab0b971ecae65c424493d4e18e /tmp/nostube.tgz
COPY prepare.cjs lock-additions.json ./
RUN --network=none tar xzf /tmp/nostube.tgz --strip-components=1 && node prepare.cjs

FROM source AS web
ENV RAYON_NUM_THREADS=2
RUN npm ci --include=dev --ignore-scripts --no-audit --no-fund
RUN --network=none bash scripts/build-server-web.sh

FROM rust:1-bookworm@sha256:e8e9a26557403bec5a37ba8b0c3f57ec0992f984ade7dee820071ab418a86b85 AS build
WORKDIR /src
COPY --from=source /src/apps/server/ ./
ENV CARGO_NET_GIT_FETCH_WITH_CLI=true CARGO_PROFILE_RELEASE_STRIP=symbols CARGO_NET_RETRY=5
RUN cargo fetch --locked
COPY --from=web /src/apps/server/web/ ./web/
RUN --network=none cargo build --frozen --release --jobs 4

FROM scratch AS binary
COPY --from=build /src/target/release/nostube-server /
COPY --from=source /src/LICENSE /LICENSE

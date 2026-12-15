FROM rust:1.98-bookworm@sha256:93ce27a88655056a51dbdd8f5f2d7ddc071c7b0070fb288a37b5a285fc83971e AS builder
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:80d588734b7817cac05fb8ea111211e8319dd999a079247323472893850cd122 https://codeload.github.com/0xB10C/miningpool-observer/tar.gz/56c211944278d14ef41ab7ce2dd8aebb0c77bae2 /tmp/upstream.tgz
RUN tar xzf /tmp/upstream.tgz --strip-components=1
COPY first-run.patch /tmp/first-run.patch
RUN git apply /tmp/first-run.patch
ENV CARGO_PROFILE_RELEASE_STRIP=symbols CARGO_NET_GIT_FETCH_WITH_CLI=true CARGO_NET_RETRY=5
RUN cargo build --locked --release --workspace && cargo test --locked --release --workspace

FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e
LABEL org.opencontainers.image.source="https://github.com/dennysubke/dennys-umbrel-app-store" \
      org.opencontainers.image.revision="56c211944278d14ef41ab7ce2dd8aebb0c77bae2" \
      org.opencontainers.image.description="0xB10C's miningpool-observer daemon and web server for Umbrel" \
      org.opencontainers.image.licenses="MIT"
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl jq postgresql-client libpq5 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /src/target/release/miningpool-observer-daemon /app/daemon
COPY --from=builder /src/target/release/miningpool-observer-web /app/web
COPY --from=builder /src/www /app/www
COPY --from=builder /src/LICENSE /src/Cargo.lock /app/
USER 1000:1000
CMD ["/app/web"]

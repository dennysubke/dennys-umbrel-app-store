FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e
ARG TARGETARCH
# These native binaries include the site, Studio and embed player. See
# .github/tests/nostube-build for the pinned Rust and npm build.
RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) sha=12b4befdc95ea7c36510dd8139379a022f541a8bdc0c3eae593c0b8b38939745 ;; \
      arm64) sha=f0a9e3c5873f193181455b2c5acdd0778018846990b437610ff5721641b785be ;; \
      *) echo "Unsupported platform: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    apt-get -o Acquire::Retries=3 update; \
    apt-get -o Acquire::Retries=3 install -y --no-install-recommends ca-certificates curl libbrotli1; \
    rm -rf /var/lib/apt/lists/*; \
    curl --fail --location --proto '=https' --retry 4 --connect-timeout 20 --max-time 300 \
      "https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/7add6aa20c28accfded58173f38500c95a3e5eeb/nostube-server-linux-$TARGETARCH.gz" \
      -o /tmp/nostube.gz; \
    echo "$sha  /tmp/nostube.gz" | sha256sum --check; \
    gzip -dc /tmp/nostube.gz > /usr/local/bin/nostube-server; \
    chmod 0755 /usr/local/bin/nostube-server; \
    rm /tmp/nostube.gz
COPY LICENSE /usr/share/doc/nostube-server/LICENSE
USER 1000:1000
ENTRYPOINT ["/usr/local/bin/nostube-server"]

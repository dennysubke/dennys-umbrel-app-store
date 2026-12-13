# syntax=docker/dockerfile:1
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 AS archives
ARG DEBIAN_FRONTEND=noninteractive
ARG TARGETARCH
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /downloads
RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) checksum='25ea71e46e1bc9c23d3e155141f174c5b8db36ffb128132ee77120c8253f567f' ;; \
      arm64) checksum='292c3a2c73225fe901ee3c173c25b4fec559ea38512b2963f2090cca3c783c16' ;; \
      *) echo "Unsupported architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    curl --fail --location --proto '=https' --tlsv1.2 --retry 3 --connect-timeout 30 --max-time 600 \
      "https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/878257e27d0374da2e1ceed3d6d200e062faa5d1/hypersomnia-server-4.5.0-linux-$TARGETARCH.tar.gz" \
      --output server.tar.gz; \
    echo "$checksum  server.tar.gz" | sha256sum --check; \
    mkdir -p /runtime; tar -xzf server.tar.gz -C /runtime; rm server.tar.gz

FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 AS runtime
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates libc++1-18 libc++abi1-18 libssl3t64 python3 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=archives /runtime/ /opt/hypersomnia/
COPY LICENSE /opt/hypersomnia/LICENSE
RUN chmod 0755 /opt/hypersomnia/launch.py \
    && mkdir -p /data && chown 1000:1000 /data
WORKDIR /opt/hypersomnia
USER 1000:1000
ENV HOME=/data HYPERSOMNIA_DAILY_UPDATE=off \
    HYPERSOMNIA_ADVERTISE_PORT=27016 HYPERSOMNIA_LOCAL_NETWORK=on
ENTRYPOINT ["/opt/hypersomnia/launch.py"]
CMD ["server"]

FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 AS browser
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
RUN curl --fail --location --proto '=https' --tlsv1.2 --retry 3 --connect-timeout 30 --max-time 600 \
      https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/878257e27d0374da2e1ceed3d6d200e062faa5d1/hypersomnia-web-4.5.0-umbrel.2.tar.gz \
      --output /tmp/web.tar.gz \
    && echo 'f75398e484a2e06b3100cf1d49b37f7873ef93f326f67d6927dc6eb68bbc6fa8  /tmp/web.tar.gz' | sha256sum --check \
    && tar -xzf /tmp/web.tar.gz -C /srv && rm /tmp/web.tar.gz

FROM caddy:2.11.7-alpine@sha256:e70b164da81ef698b3ad19af799ea6086ce6d9e48ed4079eb9fe26f6fbf14ee5 AS web
COPY --from=browser /srv/ /srv/
COPY web/ /srv/
COPY LICENSE /srv/LICENSE.txt
COPY Caddyfile /etc/caddy/Caddyfile
USER 1000:1000

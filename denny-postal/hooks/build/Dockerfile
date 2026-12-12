# BuildKit only resolves the stage selected for this device.
ARG TARGETARCH
FROM ghcr.io/postalserver/postal:3.5.0@sha256:b49888939e60708a2e0020538bde5dd0799578a93936ce372ae856e59bc4649b AS postal-amd64

# Postal publishes no ARM64 image. Build the same release from its locked source.
FROM ruby:3.4.13-slim-bookworm@sha256:b9ca1b2b1f19a50b4f496c5c3af813151dd03a19ee053c157c4ee569c1e581bb AS base
ENV BUNDLE_WITHOUT=development:test BUNDLE_FROZEN=true
WORKDIR /opt/postal/app

FROM base AS builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libmariadb-dev libyaml-dev pkg-config nodejs && \
    rm -rf /var/lib/apt/lists/* && gem install --no-document bundler -v 2.7.2
ADD --checksum=sha256:79e9d63a4f77a34f01d5e0b3dd67c30d018709c7d6d89c28c83aaf9ba5323cdc https://codeload.github.com/postalserver/postal/tar.gz/7cd8bf8f2def2bca6cb857b41cb5ec39cd855dfc /tmp/postal.tgz
RUN tar xzf /tmp/postal.tgz --strip-components=1 && echo 3.5.0 > VERSION && \
    bundle _2.7.2_ install --jobs 2 --retry 4 && \
    RAILS_GROUPS=assets bundle exec rake assets:precompile && \
    touch public/assets/.prebuilt && rm -rf tmp/cache /usr/local/bundle/cache

FROM base AS postal-arm64
RUN apt-get update && apt-get install -y --no-install-recommends curl libmariadb3 && \
    rm -rf /var/lib/apt/lists/*
COPY --from=builder /usr/local/bundle/ /usr/local/bundle/
COPY --from=builder /opt/postal/app/ /opt/postal/app/

FROM postal-${TARGETARCH} AS runtime
USER root
WORKDIR /opt/postal/app
ENV PATH="/opt/postal/app/bin:${PATH}" HOME=/tmp POSTAL_CONFIG_FILE_PATH=/config/postal.yml \
    RAILS_ENV=production EXECJS_RUNTIME=Disabled
RUN mkdir -p tmp log && chown -R 1000:1000 tmp log db && test -f public/assets/.prebuilt
COPY start.sh prepare.rb admin.rb /opt/umbrel/
USER 1000:1000
ENTRYPOINT ["/bin/sh", "/opt/umbrel/start.sh"]
CMD ["web"]

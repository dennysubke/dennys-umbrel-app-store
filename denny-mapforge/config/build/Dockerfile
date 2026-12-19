# Mapforge v2026.12. Upstream's prebuilt image targets x86-64 only.
FROM ruby:4.0.10-slim@sha256:ccc3afdcf3fdf474e7faea6b82ee071e5744c1c045bbf126cc9ecd407f8ce0df AS base
WORKDIR /rails
ENV RAILS_ENV=production BUNDLE_DEPLOYMENT=1 BUNDLE_PATH=/usr/local/bundle \
    BUNDLE_WITHOUT=development:test HTTP_PORT=3001
RUN apt-get update -qq && apt-get install -y --no-install-recommends \
    ca-certificates curl libimlib2t64 libgeos-c1t64 libjemalloc2 imagemagick fonts-noto-color-emoji \
    && rm -rf /var/lib/apt/lists/*

FROM base AS build
RUN apt-get update -qq && apt-get install -y --no-install-recommends \
    build-essential git libimlib2-dev libgeos-dev libyaml-dev pkg-config nodejs gettext \
    && rm -rf /var/lib/apt/lists/*
RUN curl --fail --location --retry 4 --silent --show-error \
      https://codeload.github.com/mapforge-org/mapforge/tar.gz/57c2b7204ad454d21e76f13c1010c5a939e8ede7 -o /tmp/mapforge.tar.gz \
    && echo 'f94e17d969e25f49f0e82277c8781b202aaaafe7e7e1fd66cd4daeb0ccd6da7d  /tmp/mapforge.tar.gz' | sha256sum -c - \
    && tar -xzf /tmp/mapforge.tar.gz --strip-components=1 && rm /tmp/mapforge.tar.gz
# All four platform-specific gems have native ARM64 packages at the locked versions.
RUN if [ "$(dpkg --print-architecture)" = arm64 ]; then sed -i 's/x86_64-linux/aarch64-linux/g' Gemfile.lock; fi \
    && gem install --no-document bundler -v 4.0.3 \
    && bundle _4.0.3_ install --jobs 2 --retry 4 \
    && rm -rf /usr/local/bundle/ruby/*/cache /usr/local/bundle/ruby/*/bundler/gems/*/.git
COPY . /rails/umbrel-build/
RUN git apply umbrel-build/owner.patch \
    && tar -czf /tmp/mapforge-source.tar.gz --exclude=tmp --exclude=log --exclude=storage . \
    && mv /tmp/mapforge-source.tar.gz public/ \
    && SECRET_KEY_BASE_DUMMY=1 bin/rails gettext:po_to_json \
    && SECRET_KEY_BASE_DUMMY=1 bin/rails assets:precompile \
    && rm -rf tmp/cache && mkdir -p tmp/pids log storage

FROM base
LABEL org.opencontainers.image.source="https://github.com/mapforge-org/mapforge" \
      org.opencontainers.image.version="2026.12" org.opencontainers.image.licenses="AGPL-3.0"
COPY --from=build /usr/local/bundle /usr/local/bundle
COPY --from=build /rails /rails
RUN groupadd -g 1000 rails && useradd --uid 1000 --gid 1000 --create-home rails \
    && chown -R rails:rails db log storage tmp
USER 1000:1000
ENTRYPOINT ["/rails/bin/docker-entrypoint"]
CMD ["./bin/thrust", "rails", "server"]

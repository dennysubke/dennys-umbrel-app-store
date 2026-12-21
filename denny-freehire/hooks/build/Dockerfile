# Upstream deploy-20261219-2138. The only build context is hooks/build.
FROM golang:1.27.5-trixie@sha256:9e90ede802d84ae4c908cea5ebd9751386bd5c925d94e51c45b38844341e4e50 AS source
WORKDIR /src
RUN curl -fsSL --retry 4 https://codeload.github.com/strelov1/freehire/tar.gz/611c15cfb2fe3188f11d0df43e18a349c0c35683 -o /tmp/source.tgz \
 && echo '1a12a1820e924d55f5a611b131bd32522d5834e96186f03dc34def2160acd8ec  /tmp/source.tgz' | sha256sum -c - \
 && tar -xzf /tmp/source.tgz --strip-components=1 && rm /tmp/source.tgz

FROM source AS binaries
ENV CGO_ENABLED=0 GOMAXPROCS=2 GOMEMLIMIT=1450MiB
RUN mkdir /out && go build -mod=readonly -trimpath -ldflags="-s -w" -o /out/ \
    ./cmd/server ./cmd/migrate ./cmd/ingest ./cmd/add-board ./cmd/reindex \
    ./cmd/recount-companies ./cmd/reindex-companies ./cmd/build-suggestions ./cmd/rollup-stats

# Upstream's Dockerfile downloads x86_64 on both platforms.
FROM source AS typst
RUN apt-get update && apt-get install -y --no-install-recommends xz-utils && rm -rf /var/lib/apt/lists/*
ARG TARGETARCH
RUN case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      amd64) arch=x86_64; sha=59b207df01be2dab9f13e80f73d04d7ff8273ffd46b3dd1b9eef5c60f3eeabea ;; \
      arm64) arch=aarch64; sha=cdf50ffc7b8ba759ed02200632eda3d78eb8b99aacb6611f4f75684990647620 ;; \
      *) exit 1 ;; \
    esac && name="typst-${arch}-unknown-linux-musl" \
 && curl -fsSL --retry 4 "https://github.com/typst/typst/releases/download/v0.15.0/$name.tar.xz" -o /tmp/typst.tar.xz \
 && echo "$sha  /tmp/typst.tar.xz" | sha256sum -c - \
 && tar -xJf /tmp/typst.tar.xz -C /tmp "$name/typst" && install -m755 "/tmp/$name/typst" /typst && /typst --version

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS backend
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl poppler-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=source /src/migrations ./migrations
COPY --from=binaries /out/ ./
COPY --from=typst /typst ./typst
COPY catalog.sh ./
ENV TYPST_BIN=/app/typst HOME=/tmp GOMAXPROCS=2
USER 1000:1000
CMD ["/bin/sh", "-ec", "./migrate && exec ./server"]

FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS frontend
ENV NODE_OPTIONS=--max-old-space-size=3072 RAYON_NUM_THREADS=2
RUN corepack enable && corepack prepare pnpm@11.7.0 --activate
COPY --from=source /src/design-system /design-system
WORKDIR /design-system
RUN pnpm install --frozen-lockfile && pnpm run build
COPY --from=source /src/web /web
WORKDIR /web
# Stage the two large compiles consecutively on small home servers.
COPY --from=binaries /out/migrate /tmp/build-order
COPY local-web.cjs /tmp/local-web.cjs
RUN node /tmp/local-web.cjs && pnpm install --frozen-lockfile && pnpm run build && pnpm prune --prod

FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS web
RUN apk add --no-cache nginx nginx-mod-http-brotli && chmod 0755 /var/lib/nginx
WORKDIR /app
COPY --from=frontend /web/build ./build
COPY --from=frontend /web/node_modules ./node_modules
COPY --from=frontend /web/package.json ./
COPY --from=source /src/web/nginx-main.conf /etc/nginx/nginx.conf
COPY --from=source /src/web/nginx.conf /etc/nginx/http.d/default.conf
COPY --from=source /src/web/docker-entrypoint.sh /usr/local/bin/entrypoint.sh
# Umbrel terminates HTTPS. Retain the port for SSR, referrals and same-origin forms.
RUN sed -i -e 's/\$host;/\$http_host;/g' -e 's/\$scheme;/https;/g' \
    -e '/listen 8080;/a\    client_max_body_size 16m;' /etc/nginx/http.d/default.conf \
 && chmod 0755 /usr/local/bin/entrypoint.sh
ENV HOME=/tmp/freehire-web/home PORT=3000 HOST=127.0.0.1 API_INTERNAL_URL=http://app:8080 \
    PROTOCOL_HEADER=x-forwarded-proto HOST_HEADER=x-forwarded-host
USER node
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

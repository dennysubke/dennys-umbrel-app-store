# Based on dpad by Sandeep Parekh (https://github.com/spar/dpad)
# Official, unmodified releases. BuildKit downloads only the target architecture.
FROM scratch AS dp-amd64
ADD --checksum=sha256:36a77df7e2e0ce0c2f2941132f4831e217fa661f952159c92fc304ea9a923daf https://github.com/spar/dpad/releases/download/v0.42.0/dpad-linux-amd64.tar.gz /dpad.tgz
FROM scratch AS dp-arm64
ADD --checksum=sha256:3d9fe2af20331a8dd1047e741f06b797bda11454bcdd56978e5a5e6be7119c39 https://github.com/spar/dpad/releases/download/v0.42.0/dpad-linux-arm64.tar.gz /dpad.tgz
FROM dp-${TARGETARCH} AS upstream

FROM golang:1.26-alpine@sha256:d8fb4fff81351d1107e8cf6e1e542e556dcb78bb55e70631c65813e4a4e685dd AS build
WORKDIR /work
ENV CGO_ENABLED=0 GOTOOLCHAIN=local GOMAXPROCS=2
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY cmd/ cmd/
RUN --network=none go test ./... && go build -trimpath -ldflags="-s -w" -o /bin/reader ./cmd/reader && \
    go build -trimpath -ldflags="-s -w" -o /bin/terminal ./cmd/web

FROM scratch AS reader
COPY --from=build /bin/reader /reader
ENTRYPOINT ["/reader"]

FROM build AS assemble
ADD --checksum=sha256:908e66e04af6c8dc6b00dd3b54de088e2e81e5ed866284fd6c2fb3c2d1c7a3f6 https://registry.npmjs.org/@xterm/xterm/-/xterm-6.0.0.tgz /xterm.tgz
ADD --checksum=sha256:26003b4517a132b64e4ff228fd88a5fda3fff5e606c76093f6dcff772e9ecec0 https://registry.npmjs.org/@xterm/addon-fit/-/addon-fit-0.11.0.tgz /fit.tgz
ADD --checksum=sha256:c9b170431b710b6b45b9753fff28d00aeffd16f5985767862060ad8c93caffcd https://registry.npmjs.org/@fontsource/jetbrains-mono/-/jetbrains-mono-5.3.1.tgz /font.tgz
COPY --from=upstream /dpad.tgz /dpad.tgz
RUN --network=none set -eu; mkdir -p /app/web; \
    for name in xterm fit font; do mkdir "$name"; tar xzf "/$name.tgz" -C "$name" --strip-components=1; done; \
    tar xzf /dpad.tgz; test "$(./dpad --version)" = "dp version v0.42.0"; \
    cp dpad /bin/terminal /app/; cp LICENSE /app/web/LICENSE.txt; cp NOTICE /app/web/NOTICE.txt; \
    cp xterm/lib/xterm.js xterm/css/xterm.css fit/lib/addon-fit.js /app/web/; \
    cp font/files/jetbrains-mono-latin-400-normal.woff2 /app/web/regular.woff2; \
    cp font/files/jetbrains-mono-latin-700-normal.woff2 /app/web/bold.woff2; \
    cat xterm/LICENSE fit/LICENSE font/LICENSE /go/pkg/mod/github.com/creack/pty@v1.1.24/LICENSE \
      /go/pkg/mod/github.com/gorilla/websocket@v1.5.3/LICENSE /usr/local/go/LICENSE > /app/web/credits.txt; \
    chmod -R a+rX /app
COPY web/ /app/web/
COPY config.yaml /app/

FROM scratch AS web
WORKDIR /app
COPY --from=assemble /app/ /app/
USER 1000:1000
ENTRYPOINT ["/app/terminal"]

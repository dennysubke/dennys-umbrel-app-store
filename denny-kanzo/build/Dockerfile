FROM alpine:3.23@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2 AS release
RUN apk add --no-cache xz
WORKDIR /release
RUN set -eu; \
    case "$(apk --print-arch)" in \
      x86_64) arch=x86_64; checksum=28dc8a84c1fb066a40bed09e4da4d6d857160b10f262786c121380756888299d ;; \
      aarch64) arch=aarch64; checksum=32004867bd9ecd8662f4ef8167f7f965afa5cf685f89847945067188aeba06fb ;; \
      *) exit 1 ;; \
    esac; \
    asset="kanzo-${arch}-unknown-linux-musl"; \
    wget -O release.tar.xz "https://github.com/emanuele-em/kanzo/releases/download/v0.4.3/${asset}.tar.xz"; \
    echo "${checksum}  release.tar.xz" | sha256sum -c -; \
    tar -xJf release.tar.xz --strip-components=1 "${asset}/kanzo" "${asset}/LICENSE"

FROM alpine:3.23@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2
RUN apk add --no-cache git ca-certificates
COPY --from=release /release/kanzo /usr/local/bin/kanzo
COPY --from=release /release/LICENSE /usr/share/licenses/kanzo/LICENSE
COPY start.sh /usr/local/bin/start-kanzo
ENV KANZO_HOME=/data HOME=/data
USER 1000:1000
ENTRYPOINT ["/usr/local/bin/start-kanzo"]

FROM node:22.23.5-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS release
ARG TARGETARCH
ARG NANOCLAW_COMMIT=3307c3e033ef3489705dfa5075553b5452baa7d9
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates curl genisoimage && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch v2026.11.0 https://github.com/nanocoai/nanoclaw.git /home/nanoclaw/nanoclaw \
    && cd /home/nanoclaw/nanoclaw && test "$(git rev-parse HEAD)" = "$NANOCLAW_COMMIT" \
    && git switch -c main \
    && git config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*' \
    && printf '\n/tools/clidash/\n' >> .git/info/exclude \
    && npm install -g pnpm@10.34.9 \
    && HUSKY=0 pnpm install --frozen-lockfile --store-dir /home/nanoclaw/.local/share/pnpm/store \
    && pnpm run build \
    && node -e "const db = new (require('better-sqlite3'))(':memory:'); db.close()"
WORKDIR /payload
COPY guest/ ./
RUN case "$TARGETARCH" in \
      amd64) arch=x86_64; digest=8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55 ;; \
      arm64) arch=aarch64; digest=b38acadd89d1d396a0f5649aa52c539edbad07f4bc7348b27b4f4b7219dd4165 ;; \
      *) exit 1 ;; esac \
    && curl --fail --location --retry 4 "https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.$arch" -o ttyd \
    && echo "$digest  ttyd" | sha256sum -c - \
    && tar -C /home/nanoclaw/nanoclaw -czf nanoclaw.tgz . \
    && tar -C /usr/local -czf node.tgz bin/node bin/npm bin/npx bin/pnpm lib/node_modules/npm lib/node_modules/pnpm LICENSE \
    && cp /home/nanoclaw/nanoclaw/assets/nanoclaw-icon.png icon.png \
    && printf '%s\n' "$NANOCLAW_COMMIT" > revision \
    && genisoimage -quiet -R -J -V NCRELEASE -o /release.iso .

FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
ARG TARGETARCH
WORKDIR /opt/nanoclaw
COPY cloud-images.sha512 ./
RUN case "$TARGETARCH" in amd64) packages='qemu-system-x86 seabios' ;; arm64) packages='qemu-system-arm qemu-efi-aarch64' ;; *) exit 1 ;; esac \
    && apt-get update && apt-get install -y --no-install-recommends $packages qemu-utils genisoimage openssl python3 curl ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && file="debian-13-genericcloud-${TARGETARCH}-20261130-2678.qcow2" \
    && curl --fail --location --retry 4 "https://cloud.debian.org/images/cloud/trixie/20261130-2678/$file" -o "$file" \
    && grep "  ${file}$" cloud-images.sha512 | sha512sum -c - && mv "$file" base.qcow2
COPY --from=release /release.iso ./
COPY cloud-config vm.py ./
USER 1000:1000
CMD ["python3", "-u", "/opt/nanoclaw/vm.py"]

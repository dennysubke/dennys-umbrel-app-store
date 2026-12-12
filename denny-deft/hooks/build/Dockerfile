# The release contains a portable Next.js build. On ARM this is a source
# stage only. No AMD64 program or dependency tree runs on the target.
ARG TARGETARCH
FROM --platform=linux/amd64 ghcr.io/maneek21/deft:0.3.0-preview.168@sha256:f94843d63458134c30c3d80c2786d53cc3feab8a9deb3da16d5f32814bf4c72c AS deft-amd64

FROM node:22-alpine@sha256:2dcba0c1231f6aeb65339ab6c76a46f4c1e5f697de5a48243abdcbf50edbc498 AS deft-arm64
WORKDIR /app
COPY --from=deft-amd64 /app/package.json /app/pnpm-workspace.yaml /app/pnpm-lock.yaml ./
COPY --from=deft-amd64 /app/packages ./packages
COPY --from=deft-amd64 /app/apps/api ./apps/api
COPY --from=deft-amd64 /app/apps/web/package.json /app/apps/web/next.config.ts ./apps/web/
# The API and workspace packages contain symlinks into pnpm's original store.
# Recreate them and all native dependencies from the release lock on ARM.
RUN rm -rf apps/api/node_modules packages/*/node_modules && \
    corepack enable && corepack prepare pnpm@11.10.0 --activate && \
    pnpm --fetch-timeout 300000 install --frozen-lockfile && \
    rm -rf /root/.local/share/pnpm/store /root/.cache/pnpm
COPY --from=deft-amd64 /app/apps/web/public ./apps/web/public
COPY --from=deft-amd64 /app/apps/web/.next ./apps/web/.next
COPY --from=deft-amd64 /app/scripts ./scripts
COPY --from=deft-amd64 /app/release ./release
COPY --from=deft-amd64 /app/modules ./modules
COPY --from=deft-amd64 /app/LICENSE /app/NOTICE /app/THIRD-PARTY-LICENSES.md ./

FROM deft-${TARGETARCH} AS runtime
WORKDIR /app
ENV COREPACK_HOME=/opt/corepack COREPACK_ENABLE_NETWORK=0 HOME=/tmp \
    NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 API_PORT=3001 \
    DEFT_RELEASE_VERSION=0.3.0-preview.168 \
    DEFT_BUILD_SOURCE_URL=https://github.com/Maneek21/Deft \
    DEFT_BUILD_COMMIT=053ac57303f65251d71f1856b514dcf811f53e0c
# The upstream entrypoint fills the public URL placeholders as the node user.
RUN mv /root/.cache/node/corepack /opt/corepack && chmod -R a+rX /opt/corepack && \
    rm -rf apps/web/.next/cache && chown -R node:node apps/web/.next && \
    mkdir -p uploads apps/api/uploads
COPY fix-schedule.mjs /opt/fix-schedule.mjs
RUN node /opt/fix-schedule.mjs
COPY start.sh /opt/deft-start.sh
USER 1000:1000
RUN test "$(pnpm --version)" = 11.10.0 && \
    node -e "require('esbuild').transformSync('const ok = 1')" && \
    test -f apps/web/.next/BUILD_ID && test -f packages/app-kit/dist/index.js
CMD ["sh", "/opt/deft-start.sh"]

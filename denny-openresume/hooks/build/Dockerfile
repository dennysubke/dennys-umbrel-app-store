FROM node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS build
WORKDIR /work
ADD --checksum=sha256:fb3a4dbb0d1384bf3a2024235303374bef0c054aabd2f6316ce1654d2cdd9fbc https://codeload.github.com/xitanggg/open-resume/tar.gz/4f8255a2c763479837f69f1dccf2a3338730cd79 /tmp/openresume.tar.gz
RUN tar xzf /tmp/openresume.tar.gz --strip-components=1 && \
    npm ci --include=dev --ignore-scripts --no-audit --no-fund
ADD --checksum=sha256:7461aefcd27c4ef0dd76f9ca5760f09466eb6b3f934432670c12132e7b3d6faa https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-6.5.438.tgz /tmp/pdfjs.tgz
COPY . packaging/
ENV NEXT_TELEMETRY_DISABLED=1 NODE_OPTIONS=--max-old-space-size=2048
RUN --network=none mkdir /tmp/pdfjs public/pdfjs && \
    tar xzf /tmp/pdfjs.tgz -C /tmp/pdfjs --strip-components=1 && \
    cp /tmp/pdfjs/legacy/build/pdf*.min.mjs public/pdfjs/ && \
    cp -R /tmp/pdfjs/cmaps /tmp/pdfjs/standard_fonts /tmp/pdfjs/iccs /tmp/pdfjs/wasm /tmp/pdfjs/LICENSE public/pdfjs/ && \
    cp LICENSE public/LICENSE.txt && node packaging/prepare.mjs && \
    npm run build && node packaging/headers.mjs && \
    tar czf out/source.tar.gz --exclude=node_modules --exclude=.next --exclude=out . && \
    chmod -R a+rX out

FROM nginx:1.30.8-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 AS web
COPY --from=build /work/out/ /srv/
COPY --from=build /work/nginx.conf /etc/nginx/nginx.conf
USER 101:101
ENTRYPOINT ["nginx", "-g", "daemon off;"]

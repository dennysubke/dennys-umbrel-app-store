FROM node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS build
WORKDIR /work
ADD --checksum=sha256:52de356a9e7dc0777763b7540e9962b5c92d3fa22472a8f90755605065d1b350 https://codeload.github.com/PrimalHQ/primal-web-app/tar.gz/17de99fb281ca56531604772763732c6ec189022 /tmp/primal.tar.gz
RUN tar xzf /tmp/primal.tar.gz --strip-components=1 && \
    npm ci --include=dev --ignore-scripts --no-audit --no-fund
COPY prepare.mjs ./
ENV NODE_OPTIONS=--max-old-space-size=2048
RUN --network=none node prepare.mjs && npm run build -- --sourcemap false && \
    cp LICENSE dist/LICENSE.txt && test -s dist/imageCacheWorker.js && chmod -R a+rX dist

FROM nginx:1.30.8-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 AS web
COPY --from=build /work/dist/ /srv/
COPY nginx.conf /etc/nginx/nginx.conf
USER 101:101
ENTRYPOINT ["nginx", "-g", "daemon off;"]

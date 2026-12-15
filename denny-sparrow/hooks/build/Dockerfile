FROM jlesage/baseimage-gui:debian-13-v4.15.3@sha256:1ee0d34e84660e8432251aef6252d3c04fed39e1209dfefe68ca8403d5f27dcd AS desktop
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN mkdir -p /config/log /config/var/tmp && chmod 1777 /config/var/tmp && \
    add-pkg ca-certificates curl procps jq fontconfig fonts-dejavu-core fonts-liberation \
        libasound2t64 libbsd0 libmd0 libx11-6 libxau6 libxcb1 libxdmcp6 libxext6 \
        libxi6 libxrender1 libxtst6 libxrandr2 libxfixes3 libxcursor1 libx11-xcb1 \
        libgtk-3-0t64 libgl1 libfontconfig1 libfreetype6 libstdc++6 libudev1 \
        libusb-1.0-0 libpcsclite1 libnss3 libssl3t64 libzstd1 zlib1g xdg-utils x11-utils && \
    fc-cache -f
ARG SPARROW_VERSION=2.5.7

FROM desktop AS verify
ARG TARGETARCH
RUN add-pkg gpg imagemagick
COPY verify.sh craigraw.asc /verify/
RUN sh /verify/verify.sh && install_app_icon.sh /opt/sparrowwallet/lib/Sparrow.png --no-tools-install

FROM desktop
COPY --from=verify /opt/sparrowwallet /opt/sparrowwallet
COPY --from=verify /opt/noVNC/app/images/icons/ /opt/noVNC/app/images/icons/
COPY --chmod=0755 startapp.sh /startapp.sh
COPY config.json session.conf /etc/sparrow/
RUN sed -i '/^location .*websockify/a\    include /etc/sparrow/session.conf;' /opt/base/etc/nginx/include/vnc.conf && \
    grep -q 'include /etc/sparrow/session.conf' /opt/base/etc/nginx/include/vnc.conf && \
    sed -i '/^server {/a\    add_header X-Frame-Options SAMEORIGIN always;' /opt/base/etc/nginx/default_site.conf && \
    set-cont-env APP_NAME "Sparrow Wallet" && set-cont-env APP_VERSION "$SPARROW_VERSION" && \
    /opt/sparrowwallet/bin/Sparrow --version > /tmp/sparrow-version && \
    grep -Fxq "Sparrow Wallet $SPARROW_VERSION" /tmp/sparrow-version && rm /tmp/sparrow-version

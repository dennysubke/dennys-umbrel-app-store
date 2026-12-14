FROM jlesage/baseimage-gui:debian-13-v4.15.3@sha256:1ee0d34e84660e8432251aef6252d3c04fed39e1209dfefe68ca8403d5f27dcd AS desktop
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN mkdir -p /config/log /config/var/tmp && chmod 1777 /config/var/tmp && \
    add-pkg ca-certificates curl procps jq openssl fontconfig fonts-dejavu-core fonts-liberation \
        libicu76 libstdc++6 libgssapi-krb5-2 libevent-2.1-7t64 libssl3t64 libzstd1 zlib1g \
        libx11-6 libxext6 libxi6 libxrandr2 libxrender1 libxfixes3 libxcursor1 libx11-xcb1 \
        libxkbcommon-x11-0 libice6 libsm6 libfontconfig1 libfreetype6 libgl1 libgtk-3-0t64 && \
    fc-cache -f
ARG WASABI_VERSION=2.8.5

FROM desktop AS verify
ARG TARGETARCH
RUN add-pkg gpg imagemagick
COPY verify.sh /verify.sh
RUN sh /verify.sh && install_app_icon.sh /tmp/wassabee.png --no-tools-install

FROM desktop
COPY --from=verify /opt/wasabi /opt/wasabi
COPY --from=verify /opt/noVNC/app/images/icons/ /opt/noVNC/app/images/icons/
COPY --chmod=0755 startapp.sh /startapp.sh
COPY mainnet.json /etc/wasabi/mainnet.json
COPY LICENSE.Wasabi /opt/wasabi/LICENSE.Wasabi
COPY session.conf /etc/wasabi/session.conf
RUN sed -i '/^location .*websockify/a\    include /etc/wasabi/session.conf;' /opt/base/etc/nginx/include/vnc.conf && \
    grep -q 'include /etc/wasabi/session.conf' /opt/base/etc/nginx/include/vnc.conf && \
    sed -i '/^server {/a\    add_header X-Frame-Options SAMEORIGIN always;' /opt/base/etc/nginx/default_site.conf && \
    set-cont-env APP_NAME "Wasabi Wallet" && set-cont-env APP_VERSION "$WASABI_VERSION" && \
    test "$(/opt/wasabi/wassabee --version)" = "Wasabi GUI $WASABI_VERSION" && \
    /opt/wasabi/BundledApps/Binaries/linux-*/Tor/tor --version

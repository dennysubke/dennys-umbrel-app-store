FROM jlesage/baseimage-gui:debian-13-v4.15.3@sha256:1ee0d34e84660e8432251aef6252d3c04fed39e1209dfefe68ca8403d5f27dcd AS desktop
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN mkdir -p /config/log /config/var/tmp && chmod 1777 /config/var/tmp && \
    add-pkg ca-certificates curl procps jq fontconfig fonts-dejavu-core fonts-liberation \
        libasound2t64 libbsd0 libmd0 libx11-6 libxau6 libxcb1 libxdmcp6 libxext6 \
        libxi6 libxrender1 libxtst6 libxrandr2 libxfixes3 libxcursor1 libx11-xcb1 \
        libgtk-3-0t64 libgl1 libfontconfig1 libfreetype6 libstdc++6 libudev1 \
        libusb-1.0-0 libpcsclite1 libnss3 libssl3t64 libzstd1 zlib1g xdg-utils x11-utils && \
    fc-cache -f
ARG ASHIGARU_VERSION=2.0.1

FROM desktop AS verify
ARG TARGETARCH
RUN add-pkg python3-bitcoinlib imagemagick
COPY verify.py /verify.py
WORKDIR /build
RUN python3 -I /verify.py && \
    chmod +x release.AppImage && ./release.AppImage --appimage-extract >/dev/null && \
    test -x squashfs-root/usr/bin/Ashigaru && \
    install_app_icon.sh /build/squashfs-root/Ashigaru.png --no-tools-install

FROM desktop
COPY --from=verify /build/squashfs-root/usr/ /opt/ashigaru/
COPY --from=verify /opt/noVNC/app/images/icons/ /opt/noVNC/app/images/icons/
COPY --chmod=0755 startapp.sh /startapp.sh
COPY config.json session.conf /etc/ashigaru/
RUN sed -i '/^location .*websockify/a\    include /etc/ashigaru/session.conf;' /opt/base/etc/nginx/include/vnc.conf && \
    grep -q 'include /etc/ashigaru/session.conf' /opt/base/etc/nginx/include/vnc.conf && \
    sed -i '/^server {/a\    add_header X-Frame-Options SAMEORIGIN always;' /opt/base/etc/nginx/default_site.conf && \
    set-cont-env APP_NAME "Ashigaru Desktop" && set-cont-env APP_VERSION "$ASHIGARU_VERSION" && \
    /opt/ashigaru/bin/Ashigaru --version > /tmp/ashigaru-version && \
    grep -Fxq "Ashigaru Desktop $ASHIGARU_VERSION" /tmp/ashigaru-version && rm /tmp/ashigaru-version

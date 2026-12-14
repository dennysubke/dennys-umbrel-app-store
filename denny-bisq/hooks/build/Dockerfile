FROM jlesage/baseimage-gui:debian-13-v4.15.3@sha256:1ee0d34e84660e8432251aef6252d3c04fed39e1209dfefe68ca8403d5f27dcd AS desktop
ARG TARGETARCH
RUN test "$TARGETARCH" = amd64 && \
    mkdir -p /config/log /config/var/tmp && chmod 1777 /config/var/tmp && \
    add-pkg ca-certificates curl procps fontconfig fonts-dejavu-core fonts-liberation \
        libgtk-3-0t64 libasound2t64 libgl1 libxtst6 libxinerama1 libxkbcommon0 && \
    fc-cache -f
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8

# Keep download, signature checks and class loading out of the startup path.
FROM desktop AS prepare
RUN add-pkg gpg xvfb xauth x11-utils imagemagick && \
    install -d -o 1000 -g 1000 -m 0700 /training /output
ARG BISQ_VERSION=1.10.13
COPY verify.sh /verify.sh
RUN sh /verify.sh && install_app_icon.sh /opt/bisq/lib/Bisq.png --no-tools-install

# No networking, user profile or Tor connection during the training run.
FROM prepare AS archive
USER 1000:1000
WORKDIR /training
ENV HOME=/training TMPDIR=/training LIBGL_ALWAYS_SOFTWARE=1
COPY archive.sh /archive.sh
RUN --network=none xvfb-run -a -s "-screen 0 1280x800x24 -nolisten tcp" sh /archive.sh && \
    mv classes.jsa /output/ && rm -rf profile .openjfx startup.lst startup.log dump.log

FROM desktop
COPY --from=prepare /opt/bisq /opt/bisq
COPY --from=prepare /opt/noVNC/app/images/icons/ /opt/noVNC/app/images/icons/
COPY --from=archive /output/classes.jsa /opt/bisq/lib/runtime/lib/server/classes.jsa
COPY --chmod=0755 startapp.sh /startapp.sh
COPY cache.conf /etc/bisq-cache.conf
RUN sed -i '1i include /etc/bisq-cache.conf;' /opt/base/etc/nginx/default_site.conf && \
    sed -i 's/add_header Cache-Control no-cache;/add_header Cache-Control $bisq_cache;/' /opt/base/etc/nginx/default_site.conf && \
    set-cont-env APP_NAME Bisq && \
    set-cont-env APP_VERSION "$(sed -n 's/^java-options=-Djpackage.app-version=//p' /opt/bisq/lib/app/Bisq.cfg)" && \
    JAVA_TOOL_OPTIONS="-Xshare:on -Xlog:class+load=info" /opt/bisq/bin/Bisq --help >/tmp/cds-check && \
    grep -Fq 'bisq.desktop.app.BisqAppMain source: shared objects file' /tmp/cds-check && rm /tmp/cds-check

FROM ghcr.io/lizardbyte/sunshine:v2026.914.233613-ubuntu-24.04@sha256:79a4584fdd1b5708f9d1cce3e111c523d07af6a1bc57130fe640322ed43e30f8
USER root
ENV HOME=/home/ubuntu \
    DISPLAY=:99 \
    XDG_RUNTIME_DIR=/run/user/1000 \
    XDG_SESSION_TYPE=x11 \
    LANG=C.UTF-8 \
    PATH="/usr/games:${PATH}"
WORKDIR /opt/desktop
RUN apt-get -o Acquire::Retries=4 update && \
    apt-get -o Acquire::Retries=4 install -y --no-install-recommends \
      ca-certificates curl dbus-daemon dbus-x11 fonts-dejavu-core icewm libcap2-bin librsvg2-bin \
      nginx-core openttd openttd-opengfx openttd-opensfx pcmanfm pulseaudio pulseaudio-utils \
      sgt-puzzles tini x11-utils x11-xserver-utils xterm xvfb && \
    rm -rf /var/lib/apt/lists/* && \
    if [ -n "$(getcap /usr/bin/sunshine)" ]; then setcap -r /usr/bin/sunshine; fi && \
    (getent passwd 1000 >/dev/null || useradd -u 1000 -m -s /bin/bash ubuntu) && \
    mkdir -p /run/user/1000 && \
    test -x /usr/games/openttd && test -x /usr/games/sgt-net && \
    ldd /usr/bin/sunshine | grep -q 'libXtst'
COPY covers.sh ./
RUN bash covers.sh
COPY apps.json sunshine.conf nginx.conf menu keys ./
COPY --chmod=0755 start session health ./
USER 1000:1000
WORKDIR /home/ubuntu
ENTRYPOINT ["/opt/desktop/start"]

FROM alpine:3.23@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2 AS source
WORKDIR /src
RUN apk add --no-cache ca-certificates patch
RUN wget -O /tmp/reclip.tar.gz https://codeload.github.com/averygan/reclip/tar.gz/1d161d15a4fe93d9b3371377f0a421dc3e965b10 && \
    echo "09e3d6489e86f9e70e363ad7f23d0f8714c9f01e6a816b0895d7f02a5011e1c0  /tmp/reclip.tar.gz" | sha256sum -c - && \
    tar -xzf /tmp/reclip.tar.gz --strip-components=1
COPY umbrel.patch /tmp/umbrel.patch
RUN patch -p1 < /tmp/umbrel.patch

FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
ENV HOME=/tmp PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt
WORKDIR /app
COPY --from=source /src/app.py /src/LICENSE ./
COPY --from=source /src/static ./static
COPY --from=source /src/templates ./templates
RUN install -d -o 1000 -g 1000 /app/downloads
USER 1000:1000
EXPOSE 8899
# ReClip keeps the download queue in the worker's memory.
CMD ["gunicorn", "--no-control-socket", "--bind", "0.0.0.0:8899", "--workers", "1", "--threads", "4", "--timeout", "600", "app:app"]

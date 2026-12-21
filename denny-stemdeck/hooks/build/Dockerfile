FROM ghcr.io/astral-sh/uv:0.9.26@sha256:9a23023be68b2ed09750ae636228e903a54a05ea56ed03a934d00fe9fbeded4b AS uv
FROM python:3.12-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS base
FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_HTTP_TIMEOUT=300 UV_NO_CACHE=1 UV_PYTHON_DOWNLOADS=never
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl unzip build-essential && rm -rf /var/lib/apt/lists/*

# StemDeck v0.22.6 and its dependency lock.
WORKDIR /src
RUN curl -fsSL --retry 4 https://codeload.github.com/stemdeckapp/stemdeck/tar.gz/f67b57179e57dddf3db26ef456e295c9bc69903a -o /tmp/source.tar.gz \
    && echo 'fefa16d5ba64f9a30dcbd0507437eec0dadf1d65e7ed8d76020b5365550ac0ad  /tmp/source.tar.gz' | sha256sum -c - \
    && tar -xzf /tmp/source.tar.gz --strip-components=1 \
    && echo '{"version":"0.22.6"}' > static/version.json

# Deno checksums from the corresponding upstream Dockerfile.
ARG TARGETARCH
ARG DENO_VERSION=v2.9.6
ARG DENO_SHA256_AMD64=394f07f4da2bebe6ce6f1e7ce0fa16429b29b08c35e3fac3fe25972676dff4b2
ARG DENO_SHA256_ARM64=9a46afc6c392c7cd2ff71a31558935545b46408d0e87f7a86908c712721c046e
RUN case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
        amd64) DENO_ARCH=x86_64-unknown-linux-gnu; DENO_SHA256="${DENO_SHA256_AMD64}" ;; \
        arm64) DENO_ARCH=aarch64-unknown-linux-gnu; DENO_SHA256="${DENO_SHA256_ARM64}" ;; \
        *) echo "Unsupported arch: ${TARGETARCH}" && exit 1 ;; \
    esac \
    && curl -fsSL --retry 4 -o /tmp/deno.zip "https://github.com/denoland/deno/releases/download/${DENO_VERSION}/deno-${DENO_ARCH}.zip" \
    && echo "${DENO_SHA256}  /tmp/deno.zip" | sha256sum -c - \
    && unzip /tmp/deno.zip -d /usr/local/bin \
    && rm /tmp/deno.zip \
    && /usr/local/bin/deno --version

# The locked ARM64 wheels already use the CPU. On AMD64 replace the CUDA
# wheels with the matching CPU variants, keeping hashes for both platforms.
RUN set -eu; \
    set -- --frozen --no-dev --no-emit-project --no-emit-package triton; \
    for name in $(sed -n 's/^name = "\(nvidia-[^"]*\)"/\1/p' uv.lock); do \
        set -- "$@" --no-emit-package "$name"; \
    done; \
    if [ "$(dpkg --print-architecture)" = amd64 ]; then \
        set -- "$@" --no-emit-package torch --no-emit-package torchaudio --no-emit-package torchvision; \
        printf '%s\n' \
        'torch @ https://download.pytorch.org/whl/cpu/torch-2.6.0%2Bcpu-cp312-cp312-linux_x86_64.whl --hash=sha256:59e78aa0c690f70734e42670036d6b541930b8eabbaa18d94e090abf14cc4d91' \
        'torchaudio @ https://download.pytorch.org/whl/cpu/torchaudio-2.6.0%2Bcpu-cp312-cp312-linux_x86_64.whl --hash=sha256:dfb1ae1d7da1e869a6a6a315cc2b2652c43e3aabb5184da4d363d1b4bb2c86a4' \
        'torchvision @ https://download.pytorch.org/whl/cpu/torchvision-0.21.0%2Bcpu-cp312-cp312-linux_x86_64.whl --hash=sha256:d6874431e678ba107b60a83f255c33f3755f06bad587b1b919aa514ec325dcd8' > /tmp/requirements.txt; \
    fi; \
    uv export "$@" >> /tmp/requirements.txt; \
    uv venv --python /usr/local/bin/python /opt/venv; \
    uv pip install --python /opt/venv/bin/python --no-deps --require-hashes -r /tmp/requirements.txt; \
    /opt/venv/bin/python scripts/prune_ytdlp_extractors.py /opt/venv/lib/python3.12/site-packages

FROM base AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates ffmpeg libchromaprint-tools libsndfile1 libsamplerate0 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -g 1000 studio && useradd --no-create-home --home-dir /data -g 1000 -u 1000 studio \
    && install -d -o 1000 -g 1000 /data
COPY --from=build /usr/local/bin/deno /usr/local/bin/deno
COPY --from=build /opt/venv /opt/venv
COPY --from=build /tmp/source.tar.gz /usr/share/doc/stemdeck/source.tar.gz
WORKDIR /app
COPY --from=build /src/app ./app
COPY --from=build /src/static ./static
COPY --from=build /src/LICENSE ./LICENSE
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 1000:1000
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "10"]

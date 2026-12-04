FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS python-base

FROM python-base AS source
# TutorLoom v1.0.7. Verify the archive before unpacking it.
ADD --checksum=sha256:345bf5f5621309448a6febecd01c6e763d5d338b9dcc5132ba2d0a0a11918ad5 https://codeload.github.com/pacewisdomhq/TutorLoom/tar.gz/409f9a1c108a199bc505a294b42866ee5e5e67dc /tmp/upstream.tar.gz
WORKDIR /src
RUN tar -xzf /tmp/upstream.tar.gz --strip-components=1 && \
    mkdir /backend && cp -a accounts analytics curriculum gamification lms_core \
    organizations rbac settings manage.py LICENSE LICENSES NOTICE /backend/

FROM node:24-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f AS frontend
WORKDIR /frontend
COPY --from=source /src/frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY --from=source /src/frontend/ ./
RUN VITE_API_BASE_URL=/api npm run build

FROM python-base AS backend
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AWS_EC2_METADATA_DISABLED=true
COPY --from=source /src/poetry.lock ./
COPY locked-requirements.py /tmp/
RUN python /tmp/locked-requirements.py > /tmp/requirements.txt && \
    pip install --no-cache-dir --require-hashes --only-binary=:all: -r /tmp/requirements.txt
COPY --from=source /backend/ ./
COPY umbrel_settings.py media_links.py initialize.py ./
RUN groupadd -g 10001 tutorloom && useradd --no-log-init -u 10001 -g tutorloom -M tutorloom && \
    DEBUG=False DB_HOST=localhost REDIS_URL=redis://localhost CELERY_BROKER_URL=redis://localhost \
    python manage.py collectstatic --no-input --verbosity 0
ENV DJANGO_SETTINGS_MODULE=umbrel_settings
USER 10001:10001
CMD ["gunicorn", "lms_core.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--timeout", "120", "--no-control-socket"]

FROM nginx:1.30.8-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 AS web
COPY --from=frontend /frontend/dist/ /usr/share/nginx/html/
COPY --from=backend /app/staticfiles/ /srv/static/
COPY --from=source /src/LICENSE /src/NOTICE /src/LICENSES/LicenseRef-PaceWisdom-Trademark.txt /usr/share/doc/tutorloom/
COPY nginx.conf /etc/nginx/conf.d/default.conf

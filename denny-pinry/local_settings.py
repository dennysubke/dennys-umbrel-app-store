import os
from urllib.parse import urlsplit

STATIC_ROOT = '/data/static'
MEDIA_ROOT = '/data/static/media'
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': '/data/production.db'}}
SECRET_KEY = os.environ['SECRET_KEY']
CSRF_TRUSTED_ORIGINS = [os.environ['PINRY_ORIGIN']]
ALLOWED_HOSTS = [urlsplit(os.environ['PINRY_ORIGIN']).hostname, '127.0.0.1', 'localhost']
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_NAME = 'pinry_session'
PUBLIC = False
ALLOW_NEW_REGISTRATIONS = True
IMAGE_AUTO_DELETE = True

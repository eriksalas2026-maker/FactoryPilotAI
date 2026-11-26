"""Configuración local y demostración HTTPS opcional, sin credenciales en el repositorio."""
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    keyfile = BASE_DIR / '.django-secret'
    try:
        SECRET_KEY = keyfile.read_text(encoding='utf-8').strip()
    except FileNotFoundError:
        try:
            with keyfile.open('x', encoding='utf-8') as f:
                SECRET_KEY = get_random_secret_key()
                f.write(SECRET_KEY)
            try:
                keyfile.chmod(0o600)
            except OSError:
                pass
        except FileExistsError:
            SECRET_KEY = keyfile.read_text(encoding='utf-8').strip()
if not SECRET_KEY:
    raise ImproperlyConfigured('Configure una clave DJANGO_SECRET_KEY válida.')
DEBUG = False
EXTERNAL_HOST = (os.getenv('FACTORYPILOT_HOST') or os.getenv('CLOUDFLARE_HOST') or '').strip().lower()
PUBLIC_ACCESS = os.getenv('FACTORYPILOT_PUBLIC', '0') == '1'
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]']
CSRF_TRUSTED_ORIGINS = []
if EXTERNAL_HOST:
    import re
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?', EXTERNAL_HOST) or '.' not in EXTERNAL_HOST:
        raise ImproperlyConfigured('FACTORYPILOT_HOST debe ser solo el dominio HTTPS, sin protocolo ni puerto.')
    if not PUBLIC_ACCESS and len(DEMO_PASSWORD) < 12:
        raise ImproperlyConfigured('Para acceso externo configure FACTORYPILOT_PASSWORD (mínimo 12 caracteres).')
    ALLOWED_HOSTS.append(EXTERNAL_HOST)
    CSRF_TRUSTED_ORIGINS.append('https://' + EXTERNAL_HOST)
    # Solo usar con el servidor ligado a loopback y el proxy de confianza.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_COOKIE_SECURE = bool(EXTERNAL_HOST)
CSRF_COOKIE_SAMESITE = 'Lax'
ROOT_URLCONF = 'factorypilot.urls'
INSTALLED_APPS = ['django.contrib.contenttypes', 'simulador']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'factorypilot.middleware.DemoAccessMiddleware',
              'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware',
              'django.middleware.clickjacking.XFrameOptionsMiddleware']
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'db.sqlite3'}}
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True}]
DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'
DATA_UPLOAD_MAX_MEMORY_SIZE = 32768
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
LANGUAGE_CODE = 'es-ec'

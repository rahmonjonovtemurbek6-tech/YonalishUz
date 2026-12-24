
import os
from datetime import timedelta
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

DEBUG = os.environ.get(
    'DJANGO_DEBUG', 'True'
).lower() in ('1', 'true', 'yes')

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'dev-insecure-yonalishuz-local-only-change-for-production-2026'
)

if not DEBUG and (
    not SECRET_KEY
    or SECRET_KEY.startswith(('dev-insecure-', 'replace-with-'))
):
    raise ImproperlyConfigured(
        'Production rejimida DJANGO_SECRET_KEY muhit oʻzgaruvchisi oʻrnatilishi shart!'
    )

# Ruxsat berilgan domenlar
_allowed = os.environ.get(
    'DJANGO_ALLOWED_HOSTS',
    '127.0.0.1,localhost'
)

ALLOWED_HOSTS = [
    h.strip() for h in _allowed.split(',') if h.strip()
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',

    'register',
    'courses',
    'learning.apps.LearningConfig',
    'career_test',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'rast' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# DATABASE

if os.environ.get('DB_ENGINE') == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'yonalishuz'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
            'PORT': os.environ.get('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


# PASSWORD VALIDATORS

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'
    },
]


# LANGUAGE

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Tashkent'

USE_I18N = True
USE_TZ = True


# STATIC FILES

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'


# MEDIA FILES

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# CORS

_cors = os.environ.get(
    'CORS_ALLOWED_ORIGINS',
    'http://localhost:5173,'
    'http://127.0.0.1:5173,'
    'http://localhost:4173,'
    'http://127.0.0.1:4173'
)

CORS_ALLOWED_ORIGINS = [
    u.strip() for u in _cors.split(',') if u.strip()
]


# CSRF

_csrf = os.environ.get(
    'DJANGO_CSRF_TRUSTED_ORIGINS',
    'https://yonalishuz.up.railway.app'
)

CSRF_TRUSTED_ORIGINS = [
    u.strip() for u in _csrf.split(',') if u.strip()
]


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# REST FRAMEWORK

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}


# JWT

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
}


# EMAIL

EMAIL_BACKEND = os.environ.get(
    'EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend'
)

DEFAULT_FROM_EMAIL = os.environ.get(
    'DEFAULT_FROM_EMAIL',
    'noreply@yonalishuz.uz'
)

EMAIL_HOST = os.environ.get(
    'EMAIL_HOST',
    'smtp.gmail.com'
)

EMAIL_PORT = int(
    os.environ.get('EMAIL_PORT', '587')
)

EMAIL_USE_TLS = os.environ.get(
    'EMAIL_USE_TLS', 'True'
).lower() in ('1', 'true', 'yes')

EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')


# SMS (Eskiz.uz)

ESKIZ_EMAIL = os.environ.get('ESKIZ_EMAIL', '')
ESKIZ_PASSWORD = os.environ.get('ESKIZ_PASSWORD', '')
ESKIZ_SENDER = os.environ.get('ESKIZ_SENDER', '4546')


# TELEGRAM BOT

TELEGRAM_BOT_TOKEN = os.environ.get(
    'TELEGRAM_BOT_TOKEN', ''
)

TELEGRAM_BOT_USERNAME = os.environ.get(
    'TELEGRAM_BOT_USERNAME', ''
).lstrip('@')

TELEGRAM_WEBHOOK_SECRET = os.environ.get(
    'TELEGRAM_WEBHOOK_SECRET', ''
)

TELEGRAM_LINK_TOKEN_TTL_MINUTES = int(
    os.environ.get('TELEGRAM_LINK_TOKEN_TTL_MINUTES', '15')
)


# WEB PUSH

VAPID_PUBLIC_KEY = os.environ.get(
    'VAPID_PUBLIC_KEY', ''
)

VAPID_PRIVATE_KEY = os.environ.get(
    'VAPID_PRIVATE_KEY', ''
)

VAPID_SUBJECT = os.environ.get(
    'VAPID_SUBJECT',
    'mailto:noreply@yonalishuz.uz'
)


# PRODUCTION / RAILWAY SECURITY

if not DEBUG:

    # Railway HTTPS redirect xatosini tuzatish
    SECURE_PROXY_SSL_HEADER = (
        'HTTP_X_FORWARDED_PROTO',
        'https'
    )

    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

    SECURE_SSL_REDIRECT = os.environ.get(
        'DJANGO_SECURE_SSL_REDIRECT',
        'True'
    ).lower() in ('1', 'true', 'yes')

    SECURE_HSTS_SECONDS = int(
        os.environ.get(
            'DJANGO_SECURE_HSTS_SECONDS',
            '3600'
        )
    )

    SECURE_HSTS_INCLUDE_SUBDOMAINS = os.environ.get(
        'DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS',
        'False'
    ).lower() in ('1', 'true', 'yes')

    SECURE_HSTS_PRELOAD = os.environ.get(
        'DJANGO_SECURE_HSTS_PRELOAD',
        'False'
    ).lower() in ('1', 'true', 'yes')

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# FILE UPLOAD

# Katta fayllar diskka yoziladi, xotirada ushlab turilmaydi
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

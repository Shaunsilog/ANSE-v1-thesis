"""
==============================================================================
ANSE Backend — Django Configuration
==============================================================================
Project: ANSE — Your Intelligent Study Companion
Maintained by: Shaun, Jonna, and Fairy 🧚

For full documentation on Django settings:
https://docs.djangoproject.com/en/6.0/topics/settings/
==============================================================================
"""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv
import dj_database_url
from django.core.exceptions import ImproperlyConfigured

# ------------------------------------------------------------------------------
# 1. BASE DIRECTORY & ENVIRONMENT SETUP
# ------------------------------------------------------------------------------
# BASE_DIR points to the root of the backend folder: e.g., 'Anse-/backend'
BASE_DIR = Path(__file__).resolve().parent.parent

# Load local environment variables from backend/.env
load_dotenv(BASE_DIR / '.env')


# ------------------------------------------------------------------------------
# 2. CORE SECURITY & HOST CONFIGURATION
# ------------------------------------------------------------------------------
# SECURITY WARNING: Keep SECRET_KEY secret in production!
SECRET_KEY = os.getenv(
    'SECRET_KEY', 
    'django-insecure-w17#uq@_kes0xynbh$ky_miq-@-78@boos79uq(x5a0*_27&9('
)

# SECURITY WARNING: Don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'True').lower() in ('true', '1', 't', 'yes')

# Hosts allowed to connect to this Django instance.
# Accepts a comma-separated list from .env, or defaults to '*' in development.
raw_allowed_hosts = os.getenv('ALLOWED_HOSTS', '*')
ALLOWED_HOSTS = [h.strip() for h in raw_allowed_hosts.split(',') if h.strip()]

# Render sets RENDER_EXTERNAL_HOSTNAME (e.g. anse-backend.onrender.com) automatically,
# so the deployed service accepts its own address without editing ALLOWED_HOSTS.
RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Production hardening (only when DEBUG is off, so local dev is unchanged).
# Render terminates HTTPS at its proxy and forwards plain HTTP with this header.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# ------------------------------------------------------------------------------
# 3. APPLICATION DEFINITION
# ------------------------------------------------------------------------------
INSTALLED_APPS = [
    # Core Django apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party packages
    'rest_framework',
    'rest_framework_simplejwt.token_blacklist',  # Lets logout cancel refresh tokens
    'corsheaders',

    # ANSE custom apps
    'accounts',
    'study',
    'progress',
    'chat',
]

MIDDLEWARE = [
    # CORS middleware must be positioned as high as possible
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    # WhiteNoise serves collected static files (admin CSS) in production; must follow SecurityMiddleware
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'backend.urls'

WSGI_APPLICATION = 'backend.wsgi.application'


# ------------------------------------------------------------------------------
# 4. CORS & CSRF CONFIGURATION
# ------------------------------------------------------------------------------
# When frontend (React/Vite) makes API requests with cookies/JWT, credentials
# MUST be allowed, and specific origins MUST be listed (wildcards * are forbidden).
CORS_ALLOW_CREDENTIALS = True

# Origins allowed to make cross-site HTTP requests
raw_cors_origins = os.getenv(
    'CORS_ALLOWED_ORIGINS',
    'http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174'
)
CORS_ALLOWED_ORIGINS = [origin.strip() for origin in raw_cors_origins.split(',') if origin.strip()]

# CSRF trusted origins (required by Django 4+ for POST/PUT requests from the frontend)
raw_csrf_origins = os.getenv(
    'CSRF_TRUSTED_ORIGINS',
    'http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174'
)
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in raw_csrf_origins.split(',') if origin.strip()]

# Allow all origins only if explicitly turned on for rapid testing without cookies
if os.getenv('CORS_ALLOW_ALL_ORIGINS', 'False').lower() in ('true', '1'):
    CORS_ALLOW_ALL_ORIGINS = True


# ------------------------------------------------------------------------------
# 5. DATABASE CONFIGURATION (Supabase PostgreSQL only)
# ------------------------------------------------------------------------------
# Supabase PostgreSQL is the ONLY database — the SQLite fallback was removed.
# Give the connection either as one DATABASE_URL (preferred, Session Pooler)
# or as separate DB_* parts. Startup fails loudly if neither is set, so nobody
# silently writes data to a local file by mistake.
#
# Session Pooler (port 5432) is the default: IPv4-friendly, supports migrations
# and persistent connections. If you ever switch to the Transaction Pooler
# (port 6543), set DB_CONN_MAX_AGE=0 and DB_DISABLE_SERVER_SIDE_CURSORS=True.
def _env_bool(name, default):
    return os.getenv(name, str(default)).lower() in ('true', '1', 't', 'yes')


DATABASE_URL = os.getenv('DATABASE_URL')
DB_CONN_MAX_AGE = int(os.getenv('DB_CONN_MAX_AGE', '600'))  # Seconds to reuse a connection
DB_CONN_HEALTH_CHECKS = _env_bool('DB_CONN_HEALTH_CHECKS', True)  # Re-check reused connections
DB_SSLMODE = os.getenv('DB_SSLMODE', 'require')  # Supabase requires SSL
DB_CONNECT_TIMEOUT = int(os.getenv('DB_CONNECT_TIMEOUT', '10'))  # Seconds before giving up

if DATABASE_URL:
    database = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=DB_CONN_MAX_AGE,
        conn_health_checks=DB_CONN_HEALTH_CHECKS,
    )
elif os.getenv('DB_HOST'):
    database = {
        'ENGINE': 'django.db.backends.postgresql',
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'NAME': os.getenv('DB_NAME', 'postgres'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'CONN_MAX_AGE': DB_CONN_MAX_AGE,
        'CONN_HEALTH_CHECKS': DB_CONN_HEALTH_CHECKS,
    }
else:
    raise ImproperlyConfigured(
        'No database configured. Set DATABASE_URL (or DB_HOST, DB_USER, '
        'DB_PASSWORD) in backend/.env - see backend/.env.example.'
    )

database.setdefault('OPTIONS', {})
database['OPTIONS'].setdefault('sslmode', DB_SSLMODE)
database['OPTIONS'].setdefault('connect_timeout', DB_CONNECT_TIMEOUT)
database['DISABLE_SERVER_SIDE_CURSORS'] = _env_bool('DB_DISABLE_SERVER_SIDE_CURSORS', False)

DATABASES = {'default': database}


# ------------------------------------------------------------------------------
# 6. DJANGO REST FRAMEWORK (DRF)
# ------------------------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'accounts.authentication.CookieJWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',  # Views can override with IsAuthenticated
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
    # Every endpoint gets the anon/user limits unless it names stricter ones.
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '120/min',
        'user': '300/min',
        'chat': '20/min',            # Per user: every message uses the GPU
        'login_ip': '20/min',
        'login_email': '10/hour',    # Slows password guessing against one account
        'signup_ip': '20/hour',
        'google_ip': '30/min',       # Every check uses an n8n execution
        'email_link_ip': '20/min',
    },
    # How many proxies sit in front of Django, so limits see the student's real IP.
    # Leave unset locally. Must be set correctly once deployed (see CLAUDE.md).
    'NUM_PROXIES': int(os.environ['DRF_NUM_PROXIES']) if os.getenv('DRF_NUM_PROXIES') else None,
}

# Login session: JWT tokens in HttpOnly cookies (CLAUDE.md, Decision 2)
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=5),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,        # Each refresh gives a new refresh token...
    'BLACKLIST_AFTER_ROTATION': True,     # ...and the old one stops working
}
AUTH_ACCESS_COOKIE = 'anse_access'
AUTH_REFRESH_COOKIE = 'anse_refresh'
AUTH_REFRESH_COOKIE_PATH = '/api/auth/'   # The browser sends it only to the auth endpoints
AUTH_COOKIE_SECURE = not DEBUG            # HTTPS only in production

# Where the verification link in emails should point
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:5173').rstrip('/')


# ------------------------------------------------------------------------------
# 7. TEMPLATES
# ------------------------------------------------------------------------------
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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


# ------------------------------------------------------------------------------
# 8. PASSWORD VALIDATION
# ------------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ------------------------------------------------------------------------------
# 9. INTERNATIONALIZATION & LOCALIZATION
# ------------------------------------------------------------------------------
LANGUAGE_CODE = 'en-us'

# Set to Manila time zone for thesis schedule and study tracking
TIME_ZONE = os.getenv('TIME_ZONE', 'Asia/Manila')

USE_I18N = True

USE_TZ = True


# ------------------------------------------------------------------------------
# 10. STATIC & MEDIA FILES
# ------------------------------------------------------------------------------
# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Filled by `collectstatic` in the Render build command

# Compressed, cache-busted static files served by WhiteNoise
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

# User-uploaded media files (profile pictures, study attachments)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ------------------------------------------------------------------------------
# 11. DEFAULT PRIMARY KEY FIELD TYPE
# ------------------------------------------------------------------------------
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

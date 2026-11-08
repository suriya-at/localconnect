import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

# Decouple configuration with fallback to os.environ
try:
    from decouple import config, Csv
except ImportError:

    def Csv():
        return lambda v: [
            s.strip() for s in str(v).split(",") if s.strip()
        ] if v else []

    def config(key, default=None, cast=None):
        val = os.environ.get(key, default)

        if val is None:
            val = default

        if val is None:
            return default

        if cast == bool:
            return str(val).lower() in ("true", "1", "yes")

        if callable(cast):
            return cast(val)

        return val


# ---------------------------------------------------------
# Security
# ---------------------------------------------------------

DEBUG = config(
    "DEBUG",
    default=True,
    cast=bool
)

SECRET_KEY = config(
    "SECRET_KEY",
    default="django-insecure-gxkmzo#jp&22*nkzy+ap=!mv%mxk&_h2(elpz2wkq%4$r=7tr"
)

GOOGLE_MAPS_API_KEY = config(
    "GOOGLE_MAPS_API_KEY",
    default=""
)

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="127.0.0.1,localhost,.azurewebsites.net,.azurecontainerapps.io,.onrender.com",
    cast=Csv()
)

if not isinstance(ALLOWED_HOSTS, (list, tuple)):
    ALLOWED_HOSTS = [
        s.strip()
        for s in str(ALLOWED_HOSTS).split(",")
        if s.strip()
    ]

# Auto-add Azure hostname if present in Azure App Service environment
azure_hostname = os.environ.get("WEBSITE_HOSTNAME", "").strip()
if azure_hostname and azure_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(azure_hostname)


# Azure / HTTPS / CSRF
csrf_trusted_env = config(
    "CSRF_TRUSTED_ORIGINS",
    default="https://*.azurewebsites.net,https://*.azurecontainerapps.io,https://*.onrender.com,https://localconnect-sbg6.onrender.com,http://localhost:8000,http://127.0.0.1:8000",
    cast=Csv()
)

CSRF_TRUSTED_ORIGINS = (
    list(csrf_trusted_env)
    if isinstance(csrf_trusted_env, (list, tuple))
    else [s.strip() for s in str(csrf_trusted_env).split(",") if s.strip()]
)

if azure_hostname:
    azure_origin = f"https://{azure_hostname}"
    if azure_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(azure_origin)

# Azure Reverse Proxy & Production SSL / Cookie Security
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
    SESSION_COOKIE_SECURE = config("SESSION_COOKIE_SECURE", default=True, cast=bool)
    CSRF_COOKIE_SECURE = config("CSRF_COOKIE_SECURE", default=True, cast=bool)


# ---------------------------------------------------------
# Application definition
# ---------------------------------------------------------

INSTALLED_APPS = []


# Channels / Daphne
try:
    import daphne
    import channels

    INSTALLED_APPS += [
        "daphne",
        "channels",
    ]

except ImportError:
    pass


INSTALLED_APPS += [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "rest_framework",

    "core",
]


# django-filter
try:
    import django_filters

    INSTALLED_APPS.append(
        "django_filters"
    )

except ImportError:
    pass


# DRF Spectacular
try:
    import drf_spectacular

    INSTALLED_APPS.append(
        "drf_spectacular"
    )

except ImportError:
    pass


# CORS
try:
    import corsheaders

    INSTALLED_APPS.append(
        "corsheaders"
    )

except ImportError:
    pass


# ---------------------------------------------------------
# Middleware
# ---------------------------------------------------------

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",

    "core.middleware.TimingMiddleware",
]


# Add CORS middleware if installed
if "corsheaders" in INSTALLED_APPS:
    MIDDLEWARE.insert(
        2,
        "corsheaders.middleware.CorsMiddleware"
    )


# ---------------------------------------------------------
# URLs
# ---------------------------------------------------------

ROOT_URLCONF = "locaconnect.urls"


# ---------------------------------------------------------
# Templates
# ---------------------------------------------------------

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [
            BASE_DIR / "templates"
        ],

        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",

                "django.contrib.auth.context_processors.auth",

                "django.contrib.messages.context_processors.messages",

                "core.context_processors.google_maps",
            ],
        },
    },
]


# ---------------------------------------------------------
# WSGI / ASGI
# ---------------------------------------------------------

WSGI_APPLICATION = "locaconnect.wsgi.application"


try:
    import daphne
    import channels

    ASGI_APPLICATION = "locaconnect.asgi.application"

    REDIS_URL = config("REDIS_URL", default="").strip()
    if REDIS_URL:
        CHANNEL_LAYERS = {
            "default": {
                "BACKEND": "channels_redis.core.RedisChannelLayer",
                "CONFIG": {
                    "hosts": [REDIS_URL],
                },
            }
        }
    else:
        CHANNEL_LAYERS = {
            "default": {
                "BACKEND": "channels.layers.InMemoryChannelLayer"
            }
        }

except ImportError:
    pass


# ---------------------------------------------------------
# Database
# ---------------------------------------------------------

db_url = config("DATABASE_URL", default="").strip()

try:
    import dj_database_url

    if db_url:
        DATABASES = {
            "default": dj_database_url.config(
                default=db_url,
                conn_max_age=600,
                conn_health_checks=True,
            )
        }
    else:
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": BASE_DIR / "db.sqlite3",
            }
        }

except ImportError:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# ---------------------------------------------------------
# Password validation
# ---------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME":
            "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },

    {
        "NAME":
            "django.contrib.auth.password_validation.MinimumLengthValidator",
    },

    {
        "NAME":
            "django.contrib.auth.password_validation.CommonPasswordValidator",
    },

    {
        "NAME":
            "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# ---------------------------------------------------------
# Internationalization
# ---------------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# ---------------------------------------------------------
# Static files
# ---------------------------------------------------------

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "static"
STATIC_ROOT.mkdir(parents=True, exist_ok=True)

# Serve collectstatic output on Render (and other single-service deployments)
# without requiring a separate Nginx/CDN configuration.
STORAGES = {
    # Keep uploaded profile and chat media on Django's local media storage.
    # Django 5.1+ requires an explicit default entry whenever STORAGES is set.
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}


# ---------------------------------------------------------
# Media files
# ---------------------------------------------------------

MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Email
# ---------------------------------------------------------

MAILERS = {
    "default": {
        "BACKEND": config(
            "EMAIL_BACKEND",
            default=(
                "django.core.mail.backends.smtp.EmailBackend"
                if not DEBUG
                else "django.core.mail.backends.console.EmailBackend"
            ),
        ),
    },
}


# ---------------------------------------------------------
# Authentication / Login
# ---------------------------------------------------------

LOGIN_URL = "login"

LOGIN_REDIRECT_URL = "/people/"

LOGOUT_REDIRECT_URL = "/login/"


# ---------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],

    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],

    "DEFAULT_PAGINATION_CLASS":
        "rest_framework.pagination.PageNumberPagination",

    "PAGE_SIZE": 5,
}


# ---------------------------------------------------------
# DRF Spectacular
# ---------------------------------------------------------

if "drf_spectacular" in INSTALLED_APPS:

    REST_FRAMEWORK[
        "DEFAULT_SCHEMA_CLASS"
    ] = "drf_spectacular.openapi.AutoSchema"

    SPECTACULAR_SETTINGS = {
        "TITLE": "LocaConnect API",

        "DESCRIPTION":
            "API documentation for LocaConnect",

        "VERSION": "1.0.0",
    }


# ---------------------------------------------------------
# CORS
# ---------------------------------------------------------

CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
]

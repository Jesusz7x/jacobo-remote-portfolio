import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SECRET_KEY = os.environ["TEAM_SECRET"]
DEBUG = False
ALLOWED_HOSTS = os.getenv("TEAM_HOSTS", "localhost,127.0.0.1,testserver").split(",")
ROOT_URLCONF = "urls"
LANGUAGE_CODE = "es"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
INSTALLED_APPS = ["django.contrib.admin","django.contrib.auth","django.contrib.contenttypes","django.contrib.sessions","django.contrib.messages","django.contrib.staticfiles","operations"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware","django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware","django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware","django.contrib.messages.middleware.MessageMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware"]
TEMPLATES = [{"BACKEND":"django.template.backends.django.DjangoTemplates","APP_DIRS":True,"OPTIONS":{"context_processors":["django.template.context_processors.request","django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
DATABASES = {"default":{"ENGINE":"django.db.backends.sqlite3","NAME":ROOT/"equipo.sqlite3","OPTIONS":{"timeout":20,"transaction_mode":"IMMEDIATE"}}}
STATIC_URL = "/static/"
STATIC_ROOT = ROOT / "staticfiles"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = os.getenv("TEAM_HTTPS") == "1"
AUTH_PASSWORD_VALIDATORS = [{"NAME":"django.contrib.auth.password_validation."+name} for name in ["MinimumLengthValidator","CommonPasswordValidator","UserAttributeSimilarityValidator","NumericPasswordValidator"]]

if os.environ.get("POSTGRES_HOST"):
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["POSTGRES_HOST"],
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
    }

MEDIA_ROOT = Path(os.environ.get("TEAM_MEDIA_ROOT", ROOT / "archivos-privados"))
if os.environ.get("TEAM_S3_BUCKET"):
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {"bucket_name": os.environ["TEAM_S3_BUCKET"],
                        "endpoint_url": os.getenv("TEAM_S3_ENDPOINT"),
                        "default_acl": None, "querystring_auth": True},
        },
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }

if os.getenv("TEAM_STATIC_MIDDLEWARE") == "1":
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

TEMPLATES[0]["DIRS"] = [ROOT / "templates"]

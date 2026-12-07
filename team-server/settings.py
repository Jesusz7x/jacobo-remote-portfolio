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

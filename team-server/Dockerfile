FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TEAM_STATIC_MIDDLEWARE=1
WORKDIR /opt/panel
COPY requirements*.txt ./
RUN --mount=type=secret,id=build_ca if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi; pip install --no-cache-dir -r requirements-postgres.txt
COPY . .
RUN chmod -R a+rX /opt/panel && useradd --create-home panel && mkdir -p /var/lib/panel/files && chown panel:panel /var/lib/panel/files && TEAM_SECRET=build python manage.py collectstatic --noinput
USER panel
CMD ["gunicorn","--bind","0.0.0.0:8080","--access-logfile","-","wsgi:application"]

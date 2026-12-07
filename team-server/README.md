# Panel de equipo
Servidor independiente para una empresa. StockPilot tramita reposiciones, Sales Desk aprueba presupuestos y Data Office revisa calidad de datos. Estos expedientes se guardan en SQLite en el servidor. Las herramientas de archivos del navegador conservan su almacenamiento local.

## Puesta en marcha local
Requiere Python 3.10 o posterior. Desde la carpeta extraída, crea un entorno virtual, actívalo e instala las dependencias. En PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:TEAM_SECRET = python -c "import secrets;print(secrets.token_urlsafe(48))"
python manage.py migrate
python roles.py
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000 --insecure
```

Abre http://127.0.0.1:8000. Conserva TEAM_SECRET en el gestor de secretos del servidor para los siguientes arranques. No compartas el superusuario. Crea cuentas individuales, activa su acceso al sitio administrativo (staff) y asigna los grupos de cada producto. Consulta lee, Operación crea expedientes y Supervisión decide mediante la lista de acciones. Los usuarios de un grupo pueden ver los expedientes de ese producto dentro de la empresa. La persona que crea un expediente no puede aprobarlo.

## Despliegue privado
Para acceso remoto, utiliza un servidor WSGI con wsgi:application detrás de HTTPS, configura TEAM_HOSTS con los dominios permitidos y TEAM_HTTPS=1. Sirve los archivos de manage.py collectstatic desde STATIC_ROOT. Usa almacenamiento persistente para equipo.sqlite3, copias verificadas y limitación de intentos de inicio de sesión en la puerta de acceso. runserver es para uso local. Cada empresa necesita una instalación separada.

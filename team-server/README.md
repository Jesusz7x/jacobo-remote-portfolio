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

## PostgreSQL

Para una instalación nueva puedes usar PostgreSQL como base de datos del panel. En Bash, desde esta carpeta, configura las variables siguientes y conserva los dos secretos en el gestor de secretos de la instalación.

```bash
export TEAM_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export POSTGRES_PASSWORD="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=55432 POSTGRES_DB=equipo POSTGRES_USER=equipo
docker compose up -d --wait
python -m pip install -r requirements-postgres.txt
python manage.py migrate
python roles.py
python manage.py createsuperuser
```

La selección de PostgreSQL abre una base independiente. Una instalación con registros en SQLite requiere una migración de datos antes de cambiar el servicio. Para generar una copia de PostgreSQL y comprobar su restauración en una base nueva:

```bash
docker compose exec -T database pg_dump -U equipo -Fc equipo > equipo.dump
docker compose exec -T database createdb -U equipo equipo_verificacion
docker compose exec -T database pg_restore --exit-on-error -U equipo -d equipo_verificacion < equipo.dump
docker compose exec -T database psql -U equipo -d equipo_verificacion -c 'SELECT count(*) FROM django_migrations'
```

En StockPilot, el grupo Operación registra recepciones, salidas y traslados desde el historial de movimientos. Cada operación lleva una referencia única, un responsable y una fecha. La API POST /api/stock/movements/ acepta los campos reference, sku, source, destination y units con sesión autenticada, permiso de operación y token CSRF. Repetir la misma referencia con los mismos datos y usuario devuelve el movimiento existente.

En Data Office, Operación puede subir dos archivos CSV con la misma cabecera y claves únicas en su primera columna. Con las dependencias de requirements-postgres.txt instaladas, ejecuta `python manage.py process_comparisons` como proceso persistente con el mismo entorno y almacenamiento que el panel. Los trabajos quedan guardados en la base de datos y siguen disponibles al cerrar el navegador. El historial permite descargar el resultado. Los archivos se guardan en TEAM_MEDIA_ROOT. Para un bucket privado compatible con S3, configura TEAM_S3_BUCKET, TEAM_S3_ENDPOINT y las credenciales del proveedor mediante variables AWS del servidor. Cada instalación atiende una sola empresa.

Con Docker, inicia la base, el panel y el proceso de archivos con `docker compose -f compose.yaml -f compose.services.yaml up -d --build`. Define TEAM_SECRET y POSTGRES_PASSWORD antes de iniciarlos. Usa `docker compose -f compose.yaml -f compose.services.yaml exec web python manage.py createsuperuser` para la primera cuenta. El panel escucha en 127.0.0.1:58080. En el servidor público, configura un proxy HTTPS, TEAM_HOSTS y TEAM_HTTPS. Redis despierta a los trabajadores al recibir archivos y PostgreSQL conserva los trabajos pendientes. Incluye el volumen files o el bucket privado en la estrategia de copias junto con la base.

Sales Desk importa un CSV de ventas en el servidor con `python manage.py import_sales ventas.csv --batch lote-001`. Requiere las columnas fecha, sucursal, producto, cantidad, precio y moneda. Polars lee y valida el archivo, y el panel muestra las ventas por fecha, sucursal y moneda. Cada lote se incorpora en una sola transacción.

El panel ofrece alertas de existencias en GET /api/stock/alerts/?threshold=5 para cuentas con permiso de consulta. En Compose, el servicio interno ASP.NET Core consulta PostgreSQL y devuelve hasta 500 saldos ordenados. Para una instalación individual sin el servicio, el panel consulta la misma base directamente.

Supervisión puede descargar diferencias para revisarlas y autorizar la exportación desde las acciones del historial. La autorización requiere una persona distinta del solicitante y registra la fecha y el responsable. Después, las cuentas con permiso de consulta pueden descargar el resultado.

## Copia portable de los datos de empresa

Ejecuta `python manage.py backup_team /ruta/privada/copia.zip` con un nombre nuevo en cada ejecución. La copia contiene usuarios, hashes de contraseñas, permisos asignados, expedientes y archivos privados. Guárdala en almacenamiento privado cifrado fuera del servidor. Para recuperar una instalación, usa la misma versión del panel, ejecuta `migrate` sobre una base nueva y configura un MEDIA_ROOT local vacío. Ejecuta `python manage.py restore_team /ruta/privada/copia.zip` antes de crear usuarios o grupos. La restauración verifica el SHA-256 de cada archivo. Las sesiones caducan al cambiar de instalación.

Para copias diarias, ejecuta `python manage.py daily_backup` en un proceso supervisado. Usa un bucket privado dedicado y configura BACKUP_ENDPOINT, BACKUP_REGION, BACKUP_BUCKET, BACKUP_KEY y BACKUP_SECRET mediante el gestor de secretos. Se guarda una copia por día UTC en panel/daily/ y se conservan siete días. Para una ejecución inmediata usa --once. Una recuperación completa requiere las credenciales del servicio y la configuración de despliegue por separado.

## Tienda digital StockPilot

La tienda pública está en /tienda/ y el panel comercial en /stock/administracion/. Operación administra fichas, fotos, precios y archivos digitales. Solo los productos activos y publicados aparecen en el catálogo público. El pedido conserva el precio y el archivo de entrega de la fecha de compra. Supervisión confirma pagos externos o cancela pedidos pendientes desde el listado administrativo. Los pedidos gratuitos habilitan inmediatamente su descarga. El enlace privado del pedido da acceso al recibo y a las descargas habilitadas. La tienda no solicita números de tarjeta. El comando opcional seed_store recibe una carpeta con downloads/ y assets/product-screens/ del portafolio para distribuir sus tres paquetes gratuitos.

### Pago en línea opcional

Configura PAYPAL_MODE=sandbox, PAYPAL_CLIENT_ID y PAYPAL_CLIENT_SECRET en el gestor de secretos para probar PayPal Checkout con una cuenta de pruebas. Para cobros reales, una cuenta comercial habilitada para el país y la moneda del negocio debe proporcionar las credenciales de producción y PAYPAL_MODE=live. El comprador autoriza el pago en PayPal y al regresar pulsa «Confirmar y verificar pago». El servidor captura y contrasta el identificador del pedido, el estado, el importe y la moneda antes de habilitar el archivo. Sin credenciales, la tienda permite coordinar y confirmar pagos externos.

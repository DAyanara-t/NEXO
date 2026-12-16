# NEXO | AI Business Automation Platform

> Plataforma de automatización comercial con inteligencia artificial, generación de cotizaciones y aprobación humana.

**Proyecto académico · v0.1.2 · Andes Capacita (empresa ficticia)**

NEXO transforma una solicitud comercial escrita en lenguaje natural en una cotización estructurada, lista para revisar y enviar. Integra un panel web, una API de negocio y flujos de automatización en n8n. Los precios, la empresa y los casos de ejemplo son ficticios.

![Panel de operaciones NEXO](docs/capturas/01-panel-operaciones.webp)

## Funcionalidades principales

- Recepción de solicitudes manuales, vía webhook o correo (IMAP mediante n8n).
- Extracción de datos con Gemini u OpenAI; modo demostración por reglas sin claves de proveedores.
- Cotización calculada con Python y `Decimal`, incluyendo descuentos e IGV de demostración.
- Revisión, corrección de datos, versionado y aprobación humana antes de enviar.
- Generación de documentos PDF, historial, métricas y registro de solicitudes enviadas.
- Automatización mediante workflows de n8n con control de duplicados y seguimiento de errores.

## Tecnologías

| Componente | Tecnología |
|---|---|
| Backend y API REST | Python · FastAPI · Pydantic |
| Base de datos | PostgreSQL · SQLAlchemy (SQLite para desarrollo local) |
| Inteligencia artificial | Gemini API · OpenAI API (opcionales) |
| Automatización | n8n · Webhooks · IMAP · SMTP |
| Interfaz | HTML · CSS · JavaScript |
| Exportación PDF | ReportLab |
| Infraestructura | Docker · Docker Compose |

## Vista previa del sistema

### 1. Centro de operaciones

El panel permite registrar solicitudes, consultar estados y revisar métricas de procesamiento. La captura superior muestra el formulario y la bandeja de solicitudes.

### 2. Extracción, cálculo y revisión

La aplicación presenta los campos extraídos, permite corregirlos y recalcula la cotización. Cada versión registra los cambios; el envío requiere aprobación.

![Detalle de una cotización con datos extraídos, cálculo e historial](docs/capturas/02-detalle-cotizacion.webp)

### 3. Documento PDF generado

La propuesta se exporta con servicios, participantes, horas, tarifas, descuentos, impuestos y condiciones de demostración.

![Cotización PDF de demostración](docs/capturas/03-cotizacion-pdf.webp)

### 4. Envío por correo y trazabilidad

El flujo de SMTP puede enviar el PDF tras la aprobación cuando el operador configura sus propias credenciales. Las capturas corresponden a distintas pruebas del usuario; el modo inicial del repositorio simula el envío.

![Ejemplo de correo con la cotización adjunta](docs/capturas/04-correo-cotizacion.webp)

![Registro de solicitudes enviadas](docs/capturas/05-registro-envios.webp)

### 5. Automatización n8n

El workflow reclama una propuesta aprobada, verifica si hay una cotización pendiente, descarga el PDF, envía por SMTP y registra el resultado.

![Workflow de envío de propuesta aprobada en n8n](docs/capturas/06-workflow-n8n.webp)

*Las capturas fueron proporcionadas como evidencia del sistema; se anonimizaron identificadores y correos personales antes de publicarlas.*

## Arquitectura

```mermaid
flowchart LR
    A[Solicitud comercial] --> B[Panel web / webhook / IMAP]
    B --> C[FastAPI: validar y registrar]
    C --> D[Extracción estructurada por IA o demo]
    D --> E[Cálculo y generación de PDF]
    E --> F{Aprobación humana}
    F -->|Corregir| D
    F -->|Aprobada| G[Simulación o workflow n8n]
    G --> H[SMTP y confirmación si está configurado]
    C --> I[(PostgreSQL)]
    E --> I
    G --> I
```

La arquitectura y los seis workflows están documentados en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) y [docs/N8N.md](docs/N8N.md).

## Empieza aquí (Windows / VS Code)

La forma principal de ejecución es Docker Compose. No necesitas instalar PostgreSQL ni n8n por separado.

1. Instala **Visual Studio Code**, **Docker Desktop** con motor Linux/WSL2, y **Python 3.12** (este último para el script de configuración y desarrollo local).
2. Descomprime el ZIP. Abre la carpeta `NEXO` en VS Code: debe contener `docker-compose.yml`.
3. En la terminal PowerShell de VS Code:

```powershell
py -3.12 scripts/setup.py
docker compose up --build -d
```

Si Python está instalado como `python`, usa `python scripts/setup.py`.

4. Abre **http://localhost:8000**. El panel intenta conectarse automáticamente en localhost. Si lo solicita, abre `.env` en VS Code y utiliza tu `API_KEY` local. Nunca publiques esa clave.
5. Pulsa **Usar ejemplo**, después **Procesar solicitud**. Revisa la extracción, descarga PDF y aprueba. Pulsa **Simular envío**: NO se envía ningún correo.
6. Abre **http://localhost:5678** y completa la creación de tu cuenta local de n8n. Esa cuenta es independiente de la clave API de NEXO.
7. Sigue [docs/N8N.md](docs/N8N.md) para importar workflows y conectar credenciales.

La primera descarga de imágenes y dependencias puede demorar. Revisa:

```powershell
docker compose ps
docker compose logs --tail 100 api
docker compose logs --tail 100 n8n
```

Para detener sin borrar datos: `docker compose down`. No añadas `-v` salvo que quieras eliminar los datos persistentes.

## Qué se incluye y qué requiere configuración

| Función | Estado en v0.1 |
|---|---|
| Panel responsive de solicitudes, búsqueda y métricas | Implementado |
| Extracción demo mediante reglas | Implementada; no es IA |
| Extracción Gemini / OpenAI | Adaptadores implementados; requiere clave y modelo compatible |
| Catálogo y precios ficticios | Implementados en `app/services.py` |
| Cálculo decimal, descuento e IGV | Implementado |
| Datos faltantes, edición y nueva versión | Implementados |
| PDF, aprobación y envío simulado | Implementados |
| Entrada por webhook e IMAP | Workflows importables; conectar credenciales y comprobar mapeo |
| Envío SMTP aprobado | Workflow importable, manual o cada minuto al activarlo |
| Prevención de solicitudes duplicadas | Message-ID único en DB |
| Prevención de repetición automática de envíos inciertos | Estado `enviando` + resolución manual |
| Historial de eventos, versiones y uso del proveedor | Implementados |
| Seguimientos vencidos | Consulta de pendientes; no envía recordatorios automáticamente |
| Relacionar respuestas con conversación anterior | No implementado: una modificación se deriva a revisión humana |
| Adjuntos de entrada / OCR / RAG | No incluidos en v0.1 |
| CRM externo, usuarios/roles propios y SaaS público | No incluidos |

## Ejemplo verificable

Solicitud: Power BI, 50 participantes, virtual, 12 horas.

- Tarifa ficticia: S/ 12 por persona y hora.
- Base: 50 × 12 × 12 = S/ 7,200.00.
- Descuento de catálogo: 10% desde 50 participantes.
- Subtotal: S/ 6,480.00.
- IGV de demostración: 18% = S/ 1,166.40.
- **Total: S/ 7,646.40.**

Se usa `Decimal`, no cálculos del LLM. Las condiciones son académicas y la propuesta no acredita disponibilidad del servicio.

## Activar IA real (opcional, en local)

Edita `.env`:

```dotenv
AI_MODE=gemini
GEMINI_API_KEY=tu_clave
GEMINI_MODEL=modelo_disponible_en_tu_cuenta
```

Alternativamente:

```dotenv
AI_MODE=openai
OPENAI_API_KEY=tu_clave
OPENAI_MODEL=modelo_compatible_con_chat_completions_y_json
```

Recrea el backend:

```powershell
docker compose up -d --force-recreate api
```

No se fija un nombre de modelo: comprueba su disponibilidad en tu proveedor. El modo Gemini usa REST GenerateContent y JSON Schema; OpenAI usa Chat Completions con JSON mode. En ambos casos Pydantic valida los datos. Un fallo queda registrado como `error_extraccion`, sin sustituir silenciosamente IA por demo. Puedes corregir manualmente o reintentar.

Se envía al proveedor el texto de la solicitud. Usa correos sintéticos para las pruebas.

## Ejecutar solo Python para desarrollar

Docker es la ruta completa. Para trabajar sobre el backend en VS Code sin Docker:

```powershell
py -3.12 scripts/setup.py
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Sin `DATABASE_URL`, utiliza SQLite en `nexo.db`, solo para desarrollo. En Compose utiliza PostgreSQL. El n8n local de Compose almacena sus propios datos en SQLite y en el volumen `n8n_data`; no comparte las tablas del negocio.

Si n8n corre en Docker y FastAPI corre en Windows, cambia en los workflows `http://api:8000` por `http://host.docker.internal:8000`. Ejecuta FastAPI con `--host 0.0.0.0` para que el contenedor pueda alcanzarlo. En la ruta completa con Compose conserva `http://api:8000`.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

`requirements-tested.txt` registra las versiones del entorno de verificación de este ZIP; `requirements.txt` define rangos compatibles. El contenedor de n8n usa `N8N_VERSION=latest` inicialmente: tras comprobarlo en tu equipo fija el tag de la versión utilizada en `.env` para reproducibilidad.

Lee [docs/VALIDACION.md](docs/VALIDACION.md) para conocer qué se probó y qué necesita una comprobación con tus servicios.

## Archivos principales

- `app/main.py`: API, estados, aprobación, outbox, seguimiento y métricas.
- `app/schemas.py`: contratos Pydantic.
- `app/db.py`: tablas SQLAlchemy.
- `app/services.py`: catálogo, extracción y PDF.
- `app/static/`: panel HTML/CSS/JavaScript sin dependencias CDN.
- `workflows/`: seis JSON de n8n sin credenciales.
- `scripts/setup.py`: crea `.env` con secretos aleatorios; no lo sobrescribe.
- `scripts/build_workflows.py`: fuente reproducible de los workflows.
- `tests/test_app.py`: comprobaciones funcionales del backend.
- `examples/solicitudes.json`: casos sintéticos.
- `docs/`: configuración, arquitectura, validación y explicación para CV.

## Acceso y alcance

Este entorno está preparado para tu computadora: los puertos Docker se publican solo en `127.0.0.1`. La API de negocio requiere `X-API-Key`; el panel conserva la clave únicamente en la sesión de la pestaña. No incluye usuarios/roles ni HTTPS para despliegue público. n8n sí tiene su cuenta local. No publiques `.env` ni exports con secretos.

No hay garantía de entrega exactamente una vez con SMTP: si el proveedor aceptó el mensaje y falló la confirmación, la solicitud queda `enviando`. Comprueba la carpeta de enviados antes de confirmar o permitir reintento en el panel.

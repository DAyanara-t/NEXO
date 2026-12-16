# Arquitectura y escenario

Andes Capacita es una empresa ficticia que recibe solicitudes de capacitación corporativa. NEXO convierte mensajes en propuestas revisables y coordina su ejecución. Es un proyecto de automatización empresarial asistida por IA, no un sistema multiagente autónomo.

## Componentes

```mermaid
flowchart TD
    A["Correo / webhook"] --> B["n8n: recepción"]
    B --> C["FastAPI: extracción y validación"]
    C --> D["Catálogo y cálculo Python"]
    C --> E["PostgreSQL"]
    D --> E
    F["Panel: revisión humana"] --> C
    E --> G["n8n: reclamar aprobada"]
    G --> H["FastAPI: PDF"]
    H --> I["SMTP"]
    I --> J["Confirmación / verificación manual"]
    J --> E
```

- n8n integra servicios y coordina eventos y acciones externas.
- FastAPI contiene las reglas del dominio. El panel usa la misma API que n8n.
- El proveedor LLM extrae datos; Pydantic comprueba el contrato.
- Los precios vienen de `CATALOG`. No se admite tarifa propuesta por un correo o LLM.
- El PDF se genera con ReportLab a partir de la cotización persistida.
- PostgreSQL almacena las solicitudes y eventos de negocio.
- n8n conserva credenciales y workflows en su propio volumen. Los PDF se generan bajo demanda; no hay repositorio de adjuntos en v0.1.

## Estados

| Estado | Significado / salida |
|---|---|
| procesando | Extracción en curso |
| error_extraccion | Revisar configuración, corregir manualmente o reintentar |
| faltan_datos | Completar campos en el panel |
| revision_humana | Consulta, reclamo, modificación u otro caso comercial |
| pendiente_aprobacion | Datos completos y precio calculado |
| aprobada | Versión autorizada; disponible para reclamar |
| enviando | n8n reclamó el envío; no se permite otro intento automático |
| enviada | Proveedor SMTP aceptó el mensaje o se verificó manualmente |
| envio_simulado | Prueba local; ningún correo enviado |

Corregir datos crea una nueva revisión y vuelve a exigir aprobación. La edición usa revisión optimista; operaciones sobre versiones antiguas devuelven 409. Una aprobación guarda la cotización exacta en el evento de auditoría.

## Persistencia

`solicitudes`: UUID, Message-ID único, cliente/correo, mensaje original, datos JSON, cotización JSON, estado, revisión, token de envío y fechas.

`eventos`: ID, solicitud, tipo, detalle JSON y fecha. Las correcciones guardan la versión anterior; aprobaciones y extracción guardan sus evidencias operativas. No se guarda razonamiento interno del modelo. Los tokens devueltos por el proveedor se registran, pero no se atribuyen porcentajes de confianza ni costos inventados.

El catálogo está en código para reducir complejidad de v0.1. Una tabla editable de servicios, clientes normalizados, conversación por thread-id y outbox independiente son ampliaciones posibles.

## Fiabilidad

- Unique constraint en Message-ID evita doble alta, incluidos intentos concurrentes.
- Reclamación condicional por estado/revisión y bloqueo PostgreSQL con SKIP LOCKED evitan tomar la misma solicitud simultáneamente.
- El token de entrega vincula la confirmación con el intento.
- Confirmar de nuevo el mismo token ya enviado es idempotente.
- Una incertidumbre SMTP no se considera automáticamente un fallo reintentable.
- El panel permite resolver una incertidumbre con justificación registrada.
- Errores de extracción conservan la solicitud, sin guardar el cuerpo del error externo ni secretos.

No es una cola distribuida con garantía exactly-once. No hay recuperación automática de procesos de extracción interrumpidos por caída del servidor ni garantía de entrega SMTP final; para producción se necesitaría un worker con leases, reconciliación del proveedor, migraciones y autenticación por usuario.

## Contratos principales

| Endpoint | Función |
|---|---|
| POST /api/requests | Registrar y extraer, deduplicando por message_id |
| GET /api/requests | Últimas 200 solicitudes |
| GET /api/requests/{id} | Detalle y eventos |
| PUT /api/requests/{id} | Corregir datos con revision |
| POST /api/requests/{id}/approve | Aprobar una versión |
| POST /api/requests/{id}/retry | Reintentar extracción fallida |
| GET /api/requests/{id}/pdf | Generar PDF |
| POST /api/requests/{id}/simulate | Simular envío aprobado |
| POST /api/outbox/claim | Reclamar una aprobada para envío real |
| POST /api/requests/{id}/sent | Confirmar con token de entrega |
| POST /api/requests/{id}/resolve | Resolver incertidumbre manualmente |
| GET /api/followups | Consultar seguimientos por antigüedad |
| GET /api/metrics | Conteos y tiempo medio |

Documentación interactiva: http://localhost:8000/docs. Usa Authorize si aparece o añade `X-API-Key` al campo del endpoint. La interfaz documenta ese header para cada operación protegida.

## Fuentes técnicas consultadas

- https://ai.google.dev/api/generate-content
- https://ai.google.dev/gemini-api/docs/generate-content/structured-output
- https://github.com/n8n-io/n8n-hosting/tree/main/docker-compose/withPostgres
- https://github.com/n8n-io/n8n-docs/blob/main/docs/build/manage-workflows/export-and-import.md
- https://github.com/n8n-io/n8n-docs/blob/main/docs/deploy/host-n8n/configure-n8n/use-the-command-line.md

Los conectores y modelos evolucionan. El ZIP contiene la estructura de workflows y los puntos de configuración para comprobarlos en tu instalación.

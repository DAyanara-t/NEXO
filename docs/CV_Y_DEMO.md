# Cómo demostrar el proyecto

## Caso de entrevista (5 minutos)

1. Explica el problema de Andes Capacita: gestionar solicitudes y cotizaciones repetitivas.
2. Muestra una solicitud incompleta: el sistema marca datos faltantes y no la aprueba.
3. Completa modalidad y duración; muestra nueva revisión, cálculo y PDF.
4. Aprueba y simula el envío. Explica que este modo no utiliza correo real.
5. Ejecuta el workflow 01 de n8n y muestra la solicitud en el panel.
6. Cuando tengas el buzón conectado, muestra entrada IMAP y envío SMTP a tu cuenta de prueba.
7. Ejecuta de nuevo el ejemplo con el mismo Message-ID para comprobar la deduplicación.
8. Explica el estado incierto de envío y por qué no se reenvía automáticamente.

## Tecnologías que puedes defender

| Tecnología/concepto | Evidencia concreta |
|---|---|
| Python / FastAPI | API del dominio con contratos y estados |
| n8n | Workflows de recepción y envío conectados a FastAPI |
| LLM | Extracción Gemini/OpenAI cuando conectes y pruebes el proveedor |
| Pydantic | Validación y errores 422 |
| PostgreSQL | Persistencia del negocio en Compose |
| Integración de APIs | HTTP Request entre n8n y backend |
| Automatización comercial | PDF, aprobación, SMTP y eventos |
| Docker | Entorno reproducible de tres servicios |
| Idempotencia | Message-ID único y confirmación por token |
| Observabilidad | Estados, eventos, tiempos y uso del proveedor |
| Pruebas | Reglas de precio, aprobación, duplicados y protección de estados |

El modo demo es extracción por reglas, no LLM. No presentes como implementados MCP, RAG, agentes autónomos, CRM externo ni procesamiento de adjuntos.

## Texto para CV (usar después de probarlo en tu entorno)

**NEXO — Automatización comercial con IA**  
Python · FastAPI · n8n · PostgreSQL · Gemini/OpenAI · Docker

Implementé un flujo de solicitudes comerciales con extracción estructurada, validación, cálculo de cotizaciones, generación de PDF y aprobación humana. Integré n8n con el backend mediante APIs y diseñé controles de duplicados, trazabilidad de versiones y manejo de envíos inciertos.

Añade métricas únicamente cuando las midas. Las 8 pruebas funcionales del ZIP no equivalen a una evaluación de exactitud del LLM. Para esa evaluación crea correos etiquetados y compara tipo, servicio, participantes, modalidad y horas por campo; separa datos de desarrollo y prueba.

## Evolución propuesta

1. Prueba y fija versiones de n8n y del modelo.
2. Añade 30–50 correos sintéticos etiquetados y evalúa extracción.
3. Correlaciona respuestas por Message-ID/In-Reply-To y thread-id.
4. Crea catálogo editable y entidades cliente/cotización independientes.
5. Añade autenticación por roles, migraciones y políticas de aprobación.
6. Integra CRM y recordatorios aprobados cuando exista un caso concreto.

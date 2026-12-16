# NEXO 0.1.1 Corrección de extracción

## Causa comprobada

Las capturas muestran HTTPStatusError: la llamada al proveedor falló antes de validar el texto. La versión anterior solo guardaba el nombre de la excepción y descartaba el estado HTTP. No es posible inferir si ese fallo concreto fue 400, 403, 404 o 429 sin un nuevo diagnóstico; tampoco significa que la solicitud fuera poco clara.

## Cambios

- Hasta tres intentos ante 408, 429, 500, 502, 503, 504 y fallos de conexión. Espera exponencial breve con variación y límite; no reintenta errores de credencial, permisos o modelo.
- Tiempo de lectura por intento de 12 segundos y conexión de 5 segundos.
- Diagnóstico sanitizado con código, explicación, estado HTTP e intentos. No conserva URL, claves, texto de error del proveedor ni cuerpo del correo en el diagnóstico.
- Respuesta JSON y contenidos vacíos se validan explícitamente. El esquema Gemini no contiene defaults ni títulos de Pydantic.
- Si falla el proveedor, respaldo local SOLO para cotizaciones simples con un servicio, modalidad, cantidad y horas explícitos. No se utiliza en ambigüedades, números negativos o decimales, fechas expresadas ni reclamos. No sustituye comprensión general del lenguaje.
- El respaldo aparece como reglas_respaldo en la trazabilidad y muestra advertencia en el panel. La revisión humana sigue siendo obligatoria; no se aprueba ni envía automáticamente.
- EXTRACTION_LOCAL_FALLBACK=false permite deshabilitar el respaldo. El valor predeterminado es true. No oculta la necesidad de corregir una API inválida.
- Modo demo conserva datos faltantes como null y reconoce empleados y hrs. El cálculo, SMTP y base de datos se conservan.
- Plantilla .env.example añadida para permitir instalación limpia. El ZIP no contiene el .env privado.

## Actualizar la instalación existente

1. Copia de este ZIP la carpeta app sobre C:\Users\Daya\NEXO\app. Copia tests si deseas ejecutar las pruebas, y .env.example como plantilla opcional.
2. Conserva tu .env actual, Docker Compose y los volúmenes. No cambies las claves de PostgreSQL o de cifrado de n8n. No reimportes los workflows que ya configuraste.
3. Desde C:\Users\Daya\NEXO ejecuta:

```powershell
docker compose up -d --build --force-recreate api
```

4. Recarga el panel con Ctrl+F5 y conecta con la API_KEY actual.
5. Abre una solicitud con error y pulsa Reintentar IA. No hace falta crear una solicitud duplicada. Una recuperación correcta permite revisar y aprobar; si hay respaldo, el panel lo indica.
6. Si sigue fallando, comparte el nuevo evento error_extraccion. El diagnóstico distingue configuración, permisos, modelo, cuota, conexión o respuesta inválida sin exponer secretos.

## Verificación

Resultado: 23 pruebas pasaron en Python 3.12. Verificación de sintaxis JavaScript y compilación Python correctas.

Las pruebas de proveedor usan HTTP simulado para reproducir cuota, indisponibilidad, modelo inexistente y respuestas inválidas. No consumen tus claves ni envían correos. La prueba real contra Gemini y Docker debe hacerse en tu equipo con tu configuración. Un límite de cuota o modelo inexistente no se arregla solo con reintentos.

Documentación oficial consultada: https://ai.google.dev/gemini-api/docs/troubleshooting

## Archivos modificados

app/extraction.py (nuevo), app/services.py, app/main.py, app/static/app.js, tests/test_extraction.py (nuevo), .env.example (nuevo), .dockerignore (nuevo), docs/ACTUALIZACION_EXTRACCION.md (nuevo).

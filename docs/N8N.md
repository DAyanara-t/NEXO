# Configuración de n8n paso a paso

## 1. Importación

En http://localhost:5678 crea tu cuenta local. Abre un workflow y usa **Import from File** (el nombre/ubicación puede variar según versión). Importa cada JSON de `workflows/`. Todos se entregan desactivados.

También puedes importar desde el contenedor:

```powershell
docker compose exec n8n n8n import:workflow --input=/imports/01_demo_manual.json
```

Si usas CLI, comprueba la propiedad de los workflows en tu cuenta antes de continuar. La importación visual es la ruta recomendada para principiantes.

## 2. Credencial para FastAPI

Crea una credencial **Header Auth**:

- Name: `X-API-Key`.
- Value: valor de `API_KEY` del archivo `.env`.

Selecciona esa credencial en TODOS los nodos HTTP Request. Cada nodo ya tiene `Generic Credential Type / Header Auth`. Los JSON no incluyen IDs ni claves reales.

Para el webhook selecciona también una credencial Header Auth en el nodo de entrada. Puede utilizar el mismo nombre/valor en este entorno local. Los clientes deben enviar ese encabezado; no dejes el webhook público sin autenticación.

## 3. Workflow 01: demostración

Selecciona la credencial del nodo **Crear solicitud** y ejecuta el workflow manualmente. Debe crear una solicitud de Power BI. Ejecutarlo otra vez recupera la misma solicitud por `message_id`, sin duplicar.

Cambia el ID y el texto en el nodo Code para generar otra solicitud. En el panel pulsa Actualizar. La aprobación siempre ocurre en el panel, no en el workflow de recepción.

## 4. Workflow 02: webhook

Configura credenciales tanto en **Entrada autenticada** como en **Procesar solicitud**. Pulsa escuchar evento de prueba en n8n y copia su URL de prueba. Para PowerShell:

```powershell
$headers = @{ 'X-API-Key' = 'PEGA_TU_API_KEY' }
$body = @{
  message_id = 'webhook-demo-001'
  cliente = 'Empresa Demo'
  email = 'cliente@example.com'
  texto = 'Cotización de Excel para 20 personas virtual de 8 horas.'
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://localhost:5678/webhook-test/nexo-solicitud' -Headers $headers -ContentType 'application/json' -Body $body
```

El endpoint de producción suele ser `/webhook/nexo-solicitud` y requiere activar/publicar el workflow. Usa las URLs exactas mostradas por tu instancia.

## 5. Workflow 03: correo IMAP

Configura una credencial IMAP en **Correo entrante** con el host, puerto, seguridad y credenciales que indique tu proveedor. Algunos proveedores requieren contraseña de aplicación u otro método; no se incluye una cuenta de correo.

Usa un buzón exclusivo para el proyecto. El workflow está pensado para mensajes de texto plano, formato **Resolved**, y no descarga adjuntos. La salida esperada del normalizador es:

```json
{
  "message_id": "<id-del-correo>",
  "cliente": "Nombre del remitente",
  "email": "remitente@example.com",
  "texto": "Solicitud original"
}
```

Primero inspecciona la salida de IMAP. Si tu versión devuelve otra forma para `from`, `messageId` o `text`, adapta **Normalizar mensaje**. Ante falta de ID/remitente/texto el flujo falla expresamente: no inventa un ID que cause duplicados.

Después de comprobar el mapeo, activa/publica el workflow y envía un correo de prueba desde otra cuenta. Una modificación se registra con estado `revision_humana`; v0.1 aún no correlaciona respuestas con solicitudes anteriores. Los correos HTML sin texto plano y adjuntos quedan fuera de alcance.

## 6. Workflow 04: SMTP con PDF

**Prueba primero el panel en modo simulation.** Para correo real:

1. Configura todas las credenciales Header Auth del workflow.
2. Configura la credencial SMTP de **Enviar SMTP** con datos de tu proveedor.
3. Cambia `fromEmail` por la dirección autorizada por tu proveedor. Mantén `toEmail` como expresión para usar el cliente real.
4. Configura en `.env` `DELIVERY_MODE=n8n` y recrea el backend:

```powershell
docker compose up -d --force-recreate api
```

5. Crea una solicitud con un destinatario de prueba bajo tu control. Aprueba en el panel.
6. Ejecuta manualmente el workflow; debe reclamar una solicitud aprobada, descargar el PDF en binario `data`, enviar y confirmar al backend.
7. Comprueba la recepción del PDF y el estado `enviada`.
8. Solo después activa/publica el workflow para el trigger **Cada minuto**. Cada ejecución toma como máximo una solicitud; si no hay aprobadas, termina sin enviar.

El PDF y el importe son de la versión aprobada. El backend impide editar mientras se está enviando.

No habilites `Retry on Fail` en el nodo SMTP ni repitas la ejecución completa desde un paso intermedio después de un fallo incierto. El estado `enviando` se excluye de siguientes reclamaciones. Revisa el proveedor; desde el panel explica la comprobación y elige **Confirmar enviado** o **Autorizar reintento**.

La respuesta SMTP indica aceptación por el servidor, no lectura ni entrega final en la bandeja del cliente.

## 7. Workflow 05: pendientes de seguimiento

Consulta solicitudes enviadas con más de `FOLLOWUP_DAYS` días desde su última actualización. No detecta respuestas ni envía recordatorios: es una lista operativa, no una decisión fiable de que el cliente no respondió. Ejecuta manualmente y revisa la salida antes de contactar.

## 8. Workflow 06: aviso de error

Configura SMTP y las direcciones `fromEmail` y `toEmail` del operador. En los ajustes de los workflows 02/03/04, selecciona este workflow como **Error Workflow**. El correo solo identifica el workflow y ejecución; no copia el texto del cliente ni claves.

Las pruebas manuales de n8n pueden no disparar Error Trigger como una ejecución activa; comprueba este comportamiento en tu versión. El error sigue siendo visible en las ejecuciones.

## 9. Edición con VS Code

Los archivos JSON contienen nodos y conexiones. Puedes editarlos, versionarlos con Git y volver a importarlos. Para regenerarlos desde el código:

```powershell
py -3.12 scripts/build_workflows.py
```

Esta acción sobrescribe los seis JSON de ejemplo. Exporta primero los workflows que hayas modificado en n8n; no sustituyas tus personalizaciones por los originales.

# NEXO 0.1.2 Panel actualizado

## Cambios solicitados

- Se retiraron el campo API_KEY y el botón Conectar. Al abrir http://localhost:8000 el panel solicita una sesión local automáticamente. El backend firma la cookie con la clave de .env: no envía esa clave al JavaScript, no la incluye en el HTML y no la guarda en sessionStorage.
- La sesión es HttpOnly y SameSite Strict, dura 12 horas y requiere el panel local. Si caduca, recarga la página. No equivale a un sistema empresarial de usuarios; si se despliega fuera del equipo local se debe incorporar autenticación adecuada.
- n8n sigue utilizando X-API-Key con sus credenciales actuales; no cambies la credencial SMTP.
- Los botones cambian de color al pasar el mouse, muestran foco al usar teclado y aumentan de tamaño brevemente al pulsarlos. Los deshabilitados no se activan. Se respeta la preferencia de movimiento reducido del sistema.
- Nuevo menú Enviadas a clientes: lee registros con estado enviada de la base de datos. Muestra cliente, correo, mensaje, servicio, total, fecha de registro y botones de detalle y PDF. Incluye búsqueda y paginación de 50 registros; no incluye envíos simulados ni aprobadas pendientes.
- La respuesta enviada y el mensaje completo pueden verse en el detalle. El PDF corresponde a la versión enviada; la API ya impide editar ese registro después del envío.
- La trazabilidad JSON desaparece del panel comercial. Se reemplaza por Historial de la solicitud con nombres y explicaciones legibles. Los eventos técnicos se conservan en la base y en la API para diagnóstico.
- Se conservan las mejoras de extracción de 0.1.1, los estados, el cálculo y el envío aprobado.

## Instalación sobre la versión existente

1. Copia toda la carpeta app del ZIP encima de C:\Users\Daya\NEXO\app. Copia las pruebas si deseas ejecutarlas.
2. Conserva tu .env actual, tu docker-compose.yml, los datos y workflows de n8n. No reimportes los JSON de ejemplo.
3. En la terminal dentro del proyecto ejecuta:

```powershell
docker compose up -d --build --force-recreate api
```

4. Abre http://localhost:8000 y recarga con Ctrl+F5. La conexión se establece automáticamente.
5. Entra en Enviadas a clientes. Si una propuesta aún está Aprobada, debe enviarse y confirmarse antes de aparecer allí.

No se modificó el esquema de la base de datos ni se borraron registros.

## Verificación

26 pruebas del backend pasaron. Incluyen sesión local sin revelar API_KEY, bloqueo de origen ajeno, compatibilidad de n8n con X-API-Key, búsqueda de enviadas y descarga PDF. Sintaxis JavaScript y referencias de elementos HTML comprobadas. No se pudo ejecutar una revisión visual con Chromium en este entorno; el navegador de prueba no se descargó correctamente. Comprueba la presentación en tu navegador tras actualizar.

Archivos principales cambiados: app/main.py, app/static/index.html, app/static/app.js, app/static/style.css, tests/test_panel.py y esta guía.

# Validación del ZIP v0.1.0

## Ejecutado en el entorno de creación

- Python 3.12.
- `python -m pytest -q`: **8 pruebas aprobadas**.
- Sintaxis del JavaScript del panel comprobada con `node --check`.
- Arranque real de FastAPI con Uvicorn y base SQLite de prueba.
- PDF de Power BI para 50 participantes y 12 horas generado y revisado.
- Seis JSON parseados; nombres de nodos únicos, conexiones con destinos existentes y todos desactivados.
- Versiones Python del entorno incluidas en `requirements-tested.txt`.

Las pruebas verifican el cálculo decimal (S/ 7,646.40), acceso por clave, deduplicación, datos faltantes, corrección y revisión desactualizada, aprobación antes del envío, PDF válido, reclamación/confirmación por token, reclamos sin cotización, cantidades inválidas y conservación de fallos de extracción.

## No ejecutado aquí

- Docker Compose ni PostgreSQL: Docker no está disponible en el entorno de creación.
- Importación/ejecución de workflows dentro de n8n: requiere tu instancia; la comprobación JSON no equivale a ejecución.
- Gemini/OpenAI reales: no se suministraron claves ni modelo.
- IMAP/SMTP reales: no se suministraron cuentas. Debes comprobar credenciales y el mapeo de salida IMAP de tu versión.
- Prueba visual/interactiva del panel en navegador: el navegador de pruebas no pudo instalarse. El HTML/CSS es responsive, pero debe revisarse en tu navegador.
- Concurrencia real sobre PostgreSQL ni pruebas de carga.

No se presenta este ZIP como sistema desplegado en producción ni como evaluación estadística de exactitud del LLM.

## Comprobación final en tu equipo

1. Arrancar con Docker Compose y comprobar `/health` y el panel.
2. Procesar el ejemplo; verificar datos, total y PDF.
3. Procesar un ejemplo incompleto; comprobar que no se puede aprobar.
4. Corregir, guardar y comprobar nueva revisión.
5. Repetir un Message-ID desde n8n; comprobar que no duplica.
6. Conectar un proveedor de IA y comparar extracción con el correo original.
7. Configurar un buzón de pruebas y probar IMAP.
8. Configurar SMTP y comprobar un envío aprobado con PDF.
9. Activar el workflow de envío por horario solo después de la prueba manual.
10. Verificar que un fallo de envío deja `enviando` y que requiere comprobación antes de otro intento.
11. Fijar en `.env` la versión de n8n comprobada y registrar el modelo usado.

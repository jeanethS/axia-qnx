# Interfaz de inspección

`uv run python -m inspector.ui --port 8765` abre la app en `http://127.0.0.1:8765`.
Para abrirla desde Safari en un iPhone de la misma red, usa `--host 0.0.0.0` y la IP local de la Mac en lugar de `127.0.0.1`. En esa modalidad cualquier dispositivo de la red puede abrirla; úsala solo en una red confiable. La app no tiene cuentas ni autenticación.

Configura `OPENAI_API_KEY` e `INSPECTOR_MODEL` en `.env`, o `OPENAI_BASE_URL` para un proveedor local compatible. La app no presenta resultados simulados. Sin un proveedor disponible, la inspección muestra error.

La ruta es: tomar o seleccionar foto/video, inspeccionar, leer hallazgos y precio, preguntar por el dictamen en el chat, revisar una solicitud LiDAR cuando una abolladura tiene confianza menor a 0.6 y abrir el reporte de corridas reales. El GLB se adjunta solo en Safari para revisión manual; no modifica el dictamen. El chat usa el resultado de la inspección activa durante 30 minutos y `CHAT_MODEL` o `INSPECTOR_MODEL` con el proveedor ya configurado; el botón Borrar chat elimina el contexto de memoria. Las fotos y videos se guardan únicamente en un directorio temporal durante la petición. Los registros de uso interactivo van a `runs/interactive/`, fuera del evaluador. Para generar el reporte, ejecuta `uv run python demo/report.py` después de tener corridas reales.

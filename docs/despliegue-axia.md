# Despliegue de AxIA

El frontend se sirve en https://axia.169.58.159.184.sslip.io desde Caddy. El backend sigue en Vercel. Esta separación permite publicar el HTML cuando Vercel rechaza nuevas compilaciones por su límite de despliegues.

## Actualizar el frontend

1. Ejecutar `uv run pytest -q` y revisar la interfaz en móvil y escritorio.
2. Copiar `demo/inspect.html` como `/srv/axia/index.html` en el servidor. El directorio público contiene solo el frontend, sin `.env`, fuentes del backend ni registros.
3. Comprobar que el SHA-256 del HTML servido coincide con el archivo revisado.

La configuración está en [`deploy/axia.Caddyfile`](../deploy/axia.Caddyfile). Antes de incorporar un cambio, guardar una copia privada del Caddyfile, validar la configuración candidata y comprobar que la configuración original no cambió durante la operación. Aplicar mediante `reload` y verificar que los sitios existentes conservan sus respuestas.

## Conexión con el backend

El navegador usa las mismas rutas relativas. Caddy envía solo las rutas enumeradas de API y `/report` al backend fijo por HTTPS. Rechaza orígenes ajenos antes de normalizar el origen para el upstream. Reenvía únicamente la cookie `inspection_session` y elimina `Authorization`; no copia otras cookies ni claves al proveedor.

Ejecutar `uv run python deploy/check.py https://axia.169.58.159.184.sslip.io` para verificar `/api/state`, `/report`, el HTML publicado, una solicitud inválida de inspección y el rechazo 403 de un origen ajeno. Esta prueba necesita un despliegue real y queda fuera de la suite offline. El borrado de chat permite comprobar el paso de la cookie sin llamar al modelo. El bloque `route` conserva el orden del filtro de origen antes del proxy.

El backend mantiene sus límites: chat en memoria efímera, sin cuentas ni autorización de producción. No usar datos de solicitantes reales. Publicar el HTML no entrena el modelo ni prueba la inferencia. El runtime actual de Vercel no incluye OpenCV para procesar video.

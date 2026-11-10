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

Estado al 9 de noviembre de 2026: el proyecto de Vercel no tiene `OPENAI_API_KEY`, así que esta app publica la página pero `/api/inspect` responde error. Para inspeccionar con ella, usarla en local.

## AXIA para el dueño (`app.py`)

La app de preinspección (`app.py` con `public/`) corre completa en el servidor, sin Vercel: https://axia-app.169.58.159.184.sslip.io

- Código: clon del repo en `/srv/axia-app`, montado de solo lectura en el contenedor `axia-app`.
- Proceso: `uv run --frozen --no-dev uvicorn app:app` sobre la imagen `ghcr.io/astral-sh/uv:python3.12-bookworm-slim`, publicado solo en `127.0.0.1:8091`, con 1.5 GB de memoria y reinicio automático.
- Entrada: bloque `axia-app.169.58.159.184.sslip.io` en `/etc/caddy/Caddyfile`, con `reverse_proxy 127.0.0.1:8091`.
- Modelo: `OPENAI_API_KEY` va en `/srv/axia-app/.env` (permisos 600, fuera de git). La app relee ese archivo en cada petición, así que no hace falta reiniciar. Sin key, `/api/inspect` responde 503 con el aviso de configuración; `/api/depth` y la evidencia funcionan igual.

Actualizar a `main`:

```bash
ssh <usuario>@<servidor> 'cd /srv/axia-app && git pull -q --ff-only && docker restart axia-app'
```

Comprobar: `curl https://axia-app.169.58.159.184.sslip.io/api/health`.

La app no tiene cuentas ni límite de uso: con la key puesta, cualquiera con el enlace la consume.

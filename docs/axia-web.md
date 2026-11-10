# AXIA en iPhone y Vercel

Un proyecto: frontend en `public/`, API FastAPI en `app.py` y motor original en `inspector/`. No necesitas un segundo servicio de backend.

## Desplegar

1. Integra estos archivos en el repositorio actualizado: `app.py`, `public/`, `vercel.json`, `.vercelignore`, `pyproject.toml`, `uv.lock`, `tests/test_web_api.py`, `INICIAR-AXIA.cmd` y este documento. La base del paquete completo es el commit `302bdf85753299464ebe71dbd1b1d35b2182d63a`. Los módulos del motor se conservaron tal como estaban en ese commit.
2. En Vercel, **Add New → Project → importa el repositorio**. Root Directory: raíz del repo. Framework Preset: **FastAPI**. Conserva los comandos automáticos del framework; no selecciones un preset de sitio estático.
3. En **Environment Variables**, agrega `OPENAI_API_KEY` con la clave de la cuenta del equipo. No la escribas en el código ni en el chat. Opcional: `INSPECTOR_MODEL=gpt-4.1-mini` y `INSPECTOR_MAX_TOKENS=1500`. Si usas otro proveedor, `OPENAI_BASE_URL` debe ser una URL HTTPS accesible desde Vercel; una dirección localhost de tu laptop no funciona desde la nube.
4. Despliega. Si agregaste variables después del primer deploy, ejecuta **Redeploy** para aplicarlas.
5. Abre la URL `https://...vercel.app` en Safari del iPhone. Comprueba que desaparece el aviso de clave pendiente, toma una foto real y analiza. Agrega la página a Inicio desde **Compartir → Agregar a pantalla de inicio** para abrirla como app.

La app no necesita acceso a la cuenta de Vercel desde el navegador del teléfono. Si Deployment Protection bloquea el acceso, abre la URL con una sesión autorizada o configura el acceso apropiado para los jueces.

## Demo

- **Evaluar**: tomar fotos con cámara trasera o elegir de galería. Hasta seis fotos, comprimidas en el navegador a JPEG de hasta 1600 px y menos de 4 MB por solicitud.
- **Analizar**: cada foto pasa por `StrandsVisionClient → inspect_image → apply_prices`. v1 usa el prompt original; v2 incorpora las lecciones calibradas. No hay respuestas simuladas.
- **Dictamen**: `demo/escaneo.py` consolida piezas/daños repetidos. Si capturas la cotización, su función `estimate` calcula el rango. Es un estimado, no una oferta ni una valuación automática. La taxonomía no distingue lados del vehículo.
- **Profundidad**: `depth_requests` indica abolladuras de baja confianza que requieren LiDAR o revisión. El navegador no captura LiDAR; el módulo GLB original se conserva para uso fuera del navegador.
- **Evidencia interna** (URL `/#evidencia`, fuera de la navegación pública): cuatro experimentos con métricas calculadas por `demo/report.py`, lecciones guardadas y evidencia de casos dev. La nueva corrida `g54mini-cal` se distingue como exploratoria. No se reentrena automáticamente al subir una foto.
- Las funciones de voz y correcciones del mecánico del repo siguen disponibles por CLI. Esta interfaz cubre la preinspección del dueño y la consulta del aprendizaje.

## API

| Ruta | Función |
| --- | --- |
| `GET /api/health` | Configuración del modelo, sin exponer secretos |
| `POST /api/inspect?version=v1|v2` | Bytes de JPEG/PNG/WebP, hasta 4 MB; inspección real |
| `POST /api/estimate` | JSON `results` (1–6 InspectionResult) y `quote_mxn` opcional; consolidación y rango |
| `POST /api/depth` | Bytes de un escaneo GLB, hasta 200 MB (`MAX_SCAN_MB`); profundidad y área de la abolladura. No llama al modelo |
| `GET /api/learning?experiment=cal|llm|tpl|g54mini` | Métricas y lecciones reales |
| `GET /api/report` | Reporte completo del proyecto en JSON |
| `GET /api/docs` | Contrato interactivo OpenAPI |

La API usa directorio temporal writable en Vercel y borra las fotos temporales al terminar. No incluye un historial persistente de inspecciones nuevas. Las llamadas al modelo consumen la cuota de la cuenta configurada.

## Local

```powershell
uv sync
Copy-Item .env.example .env  # solo si no existe
# Edita .env localmente para configurar el proveedor.
uv run python app.py
```

O ejecuta `INICIAR-AXIA.cmd`. Deja abierta la consola. Dirección: `http://127.0.0.1:8082`. Esa dirección no abre esta computadora desde un iPhone.

## Verificación realizada

- 77 pruebas de API, inspector, precios, reporte, escaneo, reglas LiDAR y profundidad GLB pasaron. El proveedor del modelo se reemplaza por fakes únicamente en los tests.
- Navegación y aprendizaje probados en navegador a 390 × 844; carga real de archivo y compresión verificadas.
- El recorrido público abre con una landing; los CTA llevan a la captura. El informe se descarga como texto legible.

No se ha hecho una llamada real al proveedor porque falta configurar la clave. Tampoco se ha desplegado en una cuenta de Vercel ni probado la cámara en un iPhone físico.

Referencias de configuración: [FastAPI en Vercel](https://vercel.com/docs/frameworks/backend/fastapi), [runtime Python](https://vercel.com/docs/functions/runtimes/python), [límites de Functions](https://vercel.com/docs/functions/limitations).

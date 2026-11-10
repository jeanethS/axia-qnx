# Especificación: inspección visual para dos usuarios

Estado: propuesta de producto. La app actual implementa una vista de inspección local para Safari; todavía no separa permisos ni recorridos por usuario. Esta especificación no describe una integración de crédito activa.

## Propósito

Una persona interesada en un crédito sobre su auto puede aportar evidencia visual y entender qué revisará un inspector. El mecánico o inspector de Kavak recibe esa evidencia, verifica los hallazgos y documenta lo que requiere revisión presencial. El dictamen visual no decide elegibilidad, monto, tasa ni aprobación de crédito. La inspección mecánica, documental y de manejo sigue siendo un proceso de Kavak, fuera de este prototipo. Kavak describe inspecciones remotas con fotos y revisiones físicas de condiciones mecánicas y estéticas en sus [términos](https://www.kavak.com/mx/terminos-y-condiciones).

## Recorrido de la persona solicitante

1. Abre la experiencia en Safari de iPhone o en una computadora. Elige «Solicitar revisión visual».
2. Toma o sube fotos de zonas exteriores y, si sirve, un video corto. Ve qué archivos adjuntó y puede corregirlos antes de enviar.
3. Recibe un acuse de evidencia y una explicación de que la revisión es preliminar. Si se comparte un resultado, ve hallazgos en lenguaje claro y puede preguntar por su significado en el chat.
4. No ve la tabla interna de precios, las lecciones del evaluador, hallazgos de otros autos ni una oferta de crédito generada por este sistema.

## Recorrido del mecánico o inspector

1. Abre el caso asignado y revisa fotos, video, hallazgos propuestos, confianza, pieza, daño y estimación por renglón.
2. Confirma, corrige o deja sin resolver cada hallazgo. Esas acciones quedan atribuidas a la persona; una corrección no se presenta como aprendizaje automático.
3. Si hay una abolladura con confianza menor a 0.6, el sistema pide una toma de profundidad. El inspector puede adjuntar un GLB exportado desde una app de escaneo en iPhone compatible y revisarlo como evidencia de superficie.
4. Puede consultar por chat el dictamen actual y abrir las lecciones y comparaciones de versiones. El chat explica la evidencia, no altera el dictamen ni las métricas.
5. Cierra la revisión visual o la deriva a inspección física. Una decisión crediticia pertenece al flujo autorizado de Kavak.

## Alcance de sensores

- **Fotos:** evidencia visual de superficies visibles. El inspector de visión puede proponer daños y un descuento estimado; la persona revisora decide qué confirmar.
- **Video:** cuadros seleccionados por el extractor existente. Una frecuencia por cuadro no equivale a un diagnóstico mecánico ni a un precio por daño.
- **LiDAR en iPhone compatible:** profundidad de superficies visibles para una abolladura dudosa. La integración web actual recibe un GLB exportado; captura directa de profundidad requeriría una app iOS que use APIs nativas como ARKit o AVFoundation. [Apple documenta la captura LiDAR en hardware compatible](https://developer.apple.com/documentation/AVFoundation/capturing-depth-using-the-lidar-camera).
- **WiFi sensing:** fuera de alcance. No se presenta como método para obtener una imagen 3D del interior de un motor metálico. El metal bloquea y refleja señales de radio; la inspección de estructuras internas requiere técnicas especializadas como radiografía o tomografía industrial. Fuentes: [NIST](https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1479.pdf), [ASNT](https://www.asnt.org/what-is-nondestructive-testing/methods/radiographic-testing).
- **Audio:** fuera de la versión actual. No se infieren fallas de motor a partir de grabaciones.

## Acceso y datos

Los dos recorridos requieren autorización distinta antes de ofrecerse a usuarios reales. La app local actual no tiene cuentas, roles, almacenamiento de casos ni aislamiento entre usuarios; por eso no debe usarse con datos de solicitantes reales. Una implementación posterior necesita autenticación, asignación de casos al inspector, controles de acceso, consentimiento para fotos/video, retención y borrado. El chat debe recibir solo el resultado del caso autorizado y mantener la clave del proveedor en el servidor.

## Criterios para una demo honesta

- El solicitante puede aportar evidencia desde Safari; el inspector puede revisar el resultado en una computadora.
- Un hallazgo dudoso de tipo `Dent` muestra «pedir profundidad». El GLB se identifica como evidencia capturada fuera del navegador, sin afirmar que Safari leyó el sensor LiDAR directamente.
- El resultado distingue propuesta automática, confirmación humana y dato no verificado.
- La pantalla no muestra una aprobación, tasa o monto de crédito calculados por este prototipo.
- Un motor no se muestra «escaneado por WiFi» ni «inspeccionado por LiDAR» internamente.

## Contrato técnico del prototipo actual

La app local arranca con `uv run python -m inspector.ui --port 8765` y sirve la interfaz en `http://127.0.0.1:8765`. Para Safari en un iPhone de la misma red se puede usar `--host 0.0.0.0` y la IP local de la Mac; ese modo expone el prototipo a la red y se limita a una red confiable. El proveedor se configura con `OPENAI_API_KEY` e `INSPECTOR_MODEL` en `.env`, o `OPENAI_BASE_URL` para un servicio local compatible. Sin proveedor, la app comunica el error. El chat usa `CHAT_MODEL` o `INSPECTOR_MODEL`, guarda el resultado de esa sesión en memoria por 30 minutos y permite borrarlo. Las fotos y videos son temporales; el log interactivo está en `runs/interactive/`, fuera del evaluador. El reporte real se genera con `uv run python demo/report.py` a partir de las corridas existentes.

## Contrato entre la interfaz y el backend

La interfaz de inspección es [`demo/inspect.html`](../demo/inspect.html). Sus peticiones usan rutas del mismo origen; las claves del proveedor permanecen en el servidor. [`web/index.html`](../web/index.html) es la landing informativa y no ejecuta inspecciones.

| Método y ruta | Entrada | Respuesta |
|---|---|---|
| `GET /` | Sin cuerpo | Interfaz de inspección |
| `GET /api/state` | Sin cuerpo | `versions`, `lessons`, `report` |
| `POST /api/inspect` | Formulario multipart con `media` y `version` | `result`, `depth_requests` y cookie `inspection_session` |
| `POST /api/chat` | JSON con `question` y la cookie de la inspección | `answer` sobre ese dictamen |
| `POST /api/chat/clear` | JSON vacío y la cookie | `cleared`; elimina el dictamen de la sesión |
| `GET /report` | Sin cuerpo | Reporte generado; si falta, comparación real conservada de 20 fotos |

[`inspector/ui.py`](../inspector/ui.py) valida el archivo y la versión antes de llamar al modelo. Rechaza archivos vacíos, imágenes inválidas y solicitudes de más de 20 MB; el alojamiento puede imponer un límite menor. Devuelve un error 400 para entradas inválidas y 502 cuando falla el proveedor. Las fotos se procesan en un directorio temporal que se elimina al terminar. El log interactivo registra identificador, versión, duración y estado, sin copiar la foto ni incorporarla a las evals.

El chat requiere la cookie del dictamen y no modifica sus hallazgos. La cookie y la sesión en memoria permiten separar dictámenes dentro de un proceso; no reemplazan cuentas ni autorización de usuarios reales.

## Backend y ciclo de aprendizaje

| Módulo | Responsabilidad |
|---|---|
| [`core/schemas.py`](../core/schemas.py) | Contratos de inspección, hallazgos, lecciones y filas de evaluación |
| [`inspector/run.py`](../inspector/run.py) | Cliente de visión con Strands, validación de salida y aplicación de precios |
| [`data/build.py`](../data/build.py), [`data/prices.py`](../data/prices.py) | Split fijo sin traslape, control de nombres duplicados y vista de precios dev |
| [`eval/score.py`](../eval/score.py) | F1 por imagen, macro-F1 del lote, recall, consistencia y base constante |
| [`learn/audit.py`](../learn/audit.py) | Lecciones con evidencia dev; writers template, LLM y calibrado |
| [`build/generate.py`](../build/generate.py) | Generación de prompts, checklist, reglas de precio y ablación |
| [`loop.py`](../loop.py) | v1 test, aprendizaje en dev, generación y medición de v2; generaciones adicionales opcionales |
| [`demo/report.py`](../demo/report.py) | Comparaciones por tag, versión y ablación, sin mezclar experimentos |
| [`scripts/release.py`](../scripts/release.py) | Verificación offline de hashes, cohortes y etiquetas del manifiesto; tres reportes separados |

El recorrido interactivo ejecuta inspección y chat. El navegador conserva en memoria las corridas de esa pestaña, con versión, resultado o error; al recargar se pierde ese historial. La comparación en pantalla resume esas inspecciones y no forma parte de la evaluación. El ciclo de mejora visible corresponde al experimento g54mini-40 ya registrado. Una inspección interactiva no dispara entrenamiento ni una promoción de v2. El loop de aprendizaje se ejecuta por separado y deja evidencia en `runs/`; los sucesores preservados están indexados en [`sucesores.md`](sucesores.md). El detalle de resultados y sus límites está en [`../demo/pitch.md`](../demo/pitch.md).

La opción `--local-first` del inspector CLI intenta modelo local y después nube solo ante errores de conexión, timeout, 429 o 5xx. No se activa en el loop de evaluación. El orden de respaldo es fijo; no vuelve determinista la respuesta del modelo. Las seeds de los logs identifican repeticiones y no prueban por sí solas que el proveedor haya fijado su muestreo.

## Operación y comprobación

Desde la raíz del repo, sin cambiar el servidor de otra sesión:

```bash
uv sync
uv run python -m inspector.ui --port 8765
```

En un worktree se sustituye `8765` por el puerto asignado en `.wt-port`. Abrir `/` permite capturar la foto, obtener el dictamen y preguntar por él. `/report` muestra resultados registrados, no una inspección nueva.

Para verificar la evidencia existente sin proveedor ni llamadas de inferencia:

```bash
uv run python scripts/release.py --manifest release.json --out /tmp/deus-evidencia
uv run pytest -q
```

El comando de cierre escribe `evidencia.json` y carpetas independientes para `oai-tpl`, `oai-llm` y `g54mini-cal`, cada una con `summary.json`, `report.html` y `pitch.md`. Comprueba los artefactos conservados; no reconstruye la procedencia histórica que no se guardó ni reproduce la inferencia. Los ceros de costo/tokens sin instrumentación no prueban consumo nulo.

[`api/index.py`](../api/index.py) adapta el mismo backend a Vercel, normaliza las rutas y acepta el origen HTTPS del propio host. El despliegue debe enrutar `/`, `/report` y `/api/*` a esa función. Los logs en `/tmp` y el chat en memoria son efímeros: pueden perderse con reinicios o atenderse desde instancias diferentes. Esta versión no ofrece persistencia compartida del chat, autenticación ni controles de cuota para un servicio público.

El harness `.uak/` coordina tareas y agentes; no es el backend de inspección ni el evaluador. Su estado formal vive en `claims`; los PRs y commits de `main` aportan evidencia de código integrado. Un PR mergeado puede seguir apareciendo en revisión si su registro no pudo reconciliarse. No equivale a que falte ese código.

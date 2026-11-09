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

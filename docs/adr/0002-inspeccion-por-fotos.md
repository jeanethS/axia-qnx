# 0002. Inspección por fotos con dataset público de daños

Estado: propuesta

## Contexto

La 0001 predecía fallas desde la ficha del auto con quejas de NHTSA. El equipo decidió que el problema central es otro: que la evaluación del estado del auto sea consistente, a partir de fotos, como la que hoy hace un mecánico con checklist. No hay datos de Kavak. CarDD, el dataset más conocido de daños, pide firmar un acuerdo y prohíbe uso comercial.

## Decisión

Inspector por fotos con un modelo de visión de OpenAI, evaluado con el dataset "Car parts and car damages" de Humans in the Loop (CC0, 814 imágenes de daño, 8 clases). El precio sale de una tabla que armamos y el agente propone precio para combinaciones que no están.

## Consecuencias

- Hay verdad etiquetada para medir detección desde la primera hora.
- Las imágenes de daño no traen la pieza, así que la pieza no se califica, solo su consistencia.
- La tabla de precios es sintética. El error en MXN mide consistencia con la tabla, no precisión comercial.
- Se descartan la predicción por ficha y el LTV de KAVAKPRÉSTAMO.

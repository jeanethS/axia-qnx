# Guion final: tres minutos

## 0:00–0:35 · El problema

En crédito automotriz, el estado del vehículo puede aportar información al avalúo. Nuestro inspector busca daños en fotos y propone un descuento estimado. Es un insumo para una persona que valúa, no determina solvencia ni garantiza una decisión financiera. Los precios de esta demostración son sintéticos.

## 0:35–1:20 · Un error que deja una lección

La primera versión inspecciona fotos de desarrollo. En `Car damages 106.png`, seed 0, la etiqueta incluye Paint chip, pero v1 no lo predijo. El auditor registra esa foto como evidencia de la lección L02: revisar explícitamente Paint chip antes de descartarlo. [Mostrar el registro](../runs/oai-tpl-v1-r1-dev.jsonl) y [la lección](../versions/estandar-oai-tpl.json). El builder usa las lecciones para crear v2; después se evalúa en fotos de test separadas. El estándar es evidencia de lo aprendido, no prueba por sí sola de que la lección mejore el resultado.

## 1:20–2:25 · Qué pasó realmente

[Mostrar la tabla completa de 20 fotos](../demo/resultados/test20.html). La métrica principal es macro-F1, promedio de tres seeds; más alto es mejor. La base constante, que responde cuatro daños sin ver la foto, obtuvo 0.36.

| Writer | v1 | v2 | v2 sin una lección | Fuente |
| --- | ---: | ---: | ---: | --- |
| Template | 0.51 | 0.32 | 0.34, sin L12 | [20 fotos](../demo/resultados/test20.md) |
| LLM | 0.45 | 0.46 | 0.50, sin L3 | [20 fotos](../demo/resultados/test20.md) |
| Calibrado | 0.47 | 0.43 | 0.41, sin L01 | [20 fotos](../demo/resultados/test20.md) |

Mostramos template y LLM gane quien gane. Ninguna v2 mejora a v1 más allá del ruido observado entre corridas de v1. Las ablaciones sugieren efectos, no los prueban. El calibrado se eligió después de ver resultados previos y se fijó antes de correrlo. Las [60 fotos](../demo/resultados/test60.md) son exploración posterior y no reemplazan esta comparación; otros modelos también son exploratorios según el [preregistro](preregistro-v2.md).

## 2:25–3:00 · Qué nos llevamos

Construimos el ciclo completo: inspeccionar, registrar errores de desarrollo, generar una versión y medirla en test. El resultado no demuestra que aprender lecciones mejore siempre al inspector. Nos deja una forma de comprobarlo sin esconder retrocesos. Costo y tokens no se midieron. Las estimaciones de reparación proceden de [precios sintéticos del equipo](../data/precios.csv), no de cotizaciones; cada fila declara su fuente. Para usarlo en un avalúo real harían falta validación y datos de precios reales.

# Falsas alarmas en autos sin daño (exploratoria)

Preregistrada en `docs/preregistro-v2.md` antes de bajar las fotos. 20 fotos de frente de autos sin daño (`F_Normal/FN_*` de `DrBimmer/comprehensive-car-damage`, las primeras 20 que lista el repo). Las fotos no están aquí porque la tarjeta no dice de dónde salen; `sha256.txt` las identifica.

gpt-4.1-mini, misma config que la corrida principal, 1 seed. Falsa alarma = reporta al menos un daño.

| Versión | Falsas alarmas | Daño inventado más común |
|---|---|---|
| Control sin ver la foto | 20/20 (100 %) | siempre los 4 |
| v1 | 11/20 (55 %) | Scratch (9) |
| v2-template (`oai-tpl`) | 8/20 (40 %) | Scratch (7) |
| v2-LLM (`oai-llm`) | 11/20 (55 %) | Scratch (9) |
| v2-calibrado (`oai-cal`) | 7/20 (35 %) | Scratch (6) |

Sin errores del modelo. Con 20 fotos y 1 seed, una diferencia de 4 fotos está dentro del ruido: sugiere, no demuestra. Las fotos son de autos usados en lotes; a la resolución que se revisó no se ven daños, pero un rayón muy fino no se puede descartar.

Lo que sí muestra: el control que gana en success sin ver la foto falla en todas, y v1 inventa rayones en la mitad de los autos limpios.

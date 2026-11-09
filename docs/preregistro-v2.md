# Qué se presenta de v2 (fijado antes de ver test)

Fecha: 2026-11-09, antes de que terminaran las corridas `oai-tpl` y `oai-llm` (20 dev, 20 test, 3 seeds, gpt-4.1-mini).

El smoke `oai-smoke` (5 dev, 5 test, 1 seed) dio macro-F1 0.578 en v1 y 0.347 en v2 con lecciones de `template_writer`. Después de ver ese número se agregó `--writer llm`. Como esa decisión ya vio test, en el pitch van las dos corridas, gane la que gane:

- v1
- v2 con lecciones de template (lo que estaba en main antes de ver test)
- v2 con lecciones de LLM (agregado después del smoke)
- ablación de cada una
- inspector constante como línea base

Ninguna se descarta por su resultado.

## Agregado: writer calibrado (#38)

Fecha: 2026-11-09, después de ver oai-tpl y oai-llm (ninguna v2 superó a v1) y antes de correr `--writer calibrated`. Este writer también se eligió con test a la vista, así que entra igual que los otros: se presenta junto a template y llm con los mismos 20 dev, 20 test y 3 seeds, gane o pierda. La ablación es "sugiere", no "detecta": el ruido entre corridas de v1 fue de 0.06.

## Agregado: gpt-5.4-mini con writer calibrado (#47)

Fecha: 2026-11-09. A diferencia de los anteriores, esta corrida se agregó después de correrla, no antes. Se presenta completa (v1, v2 y ablación) y marcada como exploratoria, junto a las de gpt-4.1-mini. No reemplaza a ninguna.

## Agregado: corridas de 60 imágenes de test

Fecha: 2026-11-09. `oai-tpl60` y `oai-llm60` se corrieron después de ver las de 20, para medir con menos ruido la diferencia entre v1 y la base. Son exploración posterior: no reemplazan a la comparación principal de 20 imágenes y se muestran completas.

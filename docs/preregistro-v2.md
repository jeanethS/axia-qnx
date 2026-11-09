# Qué se presenta de v2 (fijado antes de ver test)

Fecha: 2026-11-09, antes de que terminaran las corridas `oai-tpl` y `oai-llm` (20 dev, 20 test, 3 seeds, gpt-4.1-mini).

El smoke `oai-smoke` (5 dev, 5 test, 1 seed) dio macro-F1 0.578 en v1 y 0.347 en v2 con lecciones de `template_writer`. Después de ver ese número se agregó `--writer llm`. Como esa decisión ya vio test, en el pitch van las dos corridas, gane la que gane:

- v1
- v2 con lecciones de template (lo que estaba en main antes de ver test)
- v2 con lecciones de LLM (agregado después del smoke)
- ablación de cada una
- inspector constante como línea base

Ninguna se descarta por su resultado.

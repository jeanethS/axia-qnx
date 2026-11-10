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

## Agregado: falsas alarmas en autos sin daño (exploratoria)

Fecha: 2026-11-09, 17:25, antes de bajar o ver las fotos. El dataset principal no trae autos sin daño, así que adivinar "todo dañado" sale barato: la base constante saca 65 % de success sin ver la foto. Esta prueba mide lo contrario: si el inspector inventa daños donde no hay.

- Fotos: las primeras 20 de `F_Normal/` (frente de autos sin daño) de `DrBimmer/comprehensive-car-damage` en Hugging Face, en el orden en que las lista el repo. La tarjeta dice MIT pero no dice de dónde salen las fotos, así que no se suben al repo: solo nombres y sha256.
- Versiones: v1 y los v2 de `oai-tpl`, `oai-llm` y `oai-cal`, regenerados desde `versions/estandar-<tag>.json`. Mismo modelo y config que la corrida principal (gpt-4.1-mini, `eval/config.py`), 1 seed.
- Métrica: porcentaje de fotos donde reporta al menos un daño (falsa alarma). Un error del modelo cuenta como fallo. La base constante da 100 % por definición.
- Se presenta completa, gane quien gane. No cambia `eval/`, etiquetas ni split, y no reemplaza la comparación principal.

## Agregado: fine-tuning de gpt-4.1-mini (exploratoria)

Fecha: 2026-11-09, 17:37, antes de entrenar. Pregunta: cuánto da reentrenar el mismo modelo frente a aprender con lecciones.

- Entrenamiento: fine-tuning supervisado de gpt-4.1-mini en la API de OpenAI con las 360 imágenes `dev_train` de `finetune/export_dataset.py` (solo dev, nada de test). Imágenes a 512 px, el mismo prompt corto del notebook de Colab (`{"danos": [...]}`), defaults de la API salvo 2 épocas.
- Evaluación: las mismas 20 fotos de test y 3 seeds de la comparación principal. Se comparan gpt-4.1-mini base y el fine-tuneado con ese mismo prompt corto, macro-F1 del lote con `eval.score.macro_f1`, más el control sin ver la foto.
- v1 y v2 usan otro prompt (`InspectionResult` con piezas y precios), así que la comparación contra ellos es indirecta y se dice así.
- Si el entrenamiento no termina antes del cierre, se reporta como no medido. Se presenta gane quien gane.

Resultado del intento (17:40): la API respondió 403, "OpenAI is winding down the fine-tuning platform and your organization is no longer able to create new fine-tuning training jobs". No se entrenó nada: el fine-tuning queda no medido. `finetune/openai_ft.py` arma el dataset (solo dev) y lanza el job por si se reabre o para otro proveedor.

## Agregado: LoRA local de Qwen3-VL-2B con MLX (exploratoria)

Fecha: 2026-11-09, 17:41, con el entrenamiento corriendo y antes de evaluar el LoRA. Como la API de OpenAI ya no entrena, se entrena localmente en la Mac (M2) con `mlx-vlm`: `mlx-community/Qwen3-VL-2B-Instruct-4bit`, LoRA rango 8, lr 1e-4, 1 época, batch 1, sobre las mismas 360 imágenes `dev_train` a 384 px. Se evalúan base y LoRA en las 20 fotos de test de la corrida principal con decodificación greedy (1 corrida, determinista) y el prompt corto `{"danos": [...]}`. Es otro modelo y otro prompt que v1 y v2: la comparación con ellos es indirecta. Se presenta gane quien gane.

## Agregado: corridas de Joahan que entraron con #56 (exploratorias, registradas después)

Fecha: 2026-11-09, 17:52. Estas corridas entraron a `runs/` con #56 y se registran aquí después de correrlas. Ninguna es parte de la comparación principal de 20 fotos (`oai-tpl`, `oai-llm`, `oai-cal`) y no deben mostrarse junto a ella sin esta etiqueta:

- `smoke-gpt-5.5-*`: gpt-5.5, 10 fotos de test, 1 seed. Prueba de humo.
- `smoke-gpt-5.4-mini-*`: gpt-5.4-mini, 10 fotos, 1 seed. Prueba de humo.
- `g54mini-40-*`: gpt-5.4-mini, 40 fotos, 3 seeds, v1, v2 y v3, con ablación de detección y de precio.
- `oai-cal-j-*`: repetición de Joahan del writer calibrado con gpt-4.1-mini, 20 fotos, 3 seeds. Es una corrida distinta de `oai-cal` y no la reemplaza.

Un dashboard que lea todo `runs/` las va a mostrar como tags separados. Para el pitch, la comparación principal se genera solo con los tres tags de arriba más la base.

## Agregado: compuerta de promoción en val, `gate-cal` (exploratoria, registrada después)

Fecha: 2026-11-09, 20:49, después de correrla y de ver sus resultados. No es parte de la comparación principal y no debe mostrarse junto a ella sin esta etiqueta.

Comando, sobre `main` en `1dc04f6`: `loop.py --dev-n 20 --val-n 100 --seeds 3 --writer calibrated --tag gate-cal`, con gpt-4.1-mini. Las 20 fotos de test son las mismas de `oai-cal`. Las 100 de val son de dev, no se cruzan con test ni con las 20 que vio el auditor.

| Conjunto | Métrica | v1 | v2 | v2 − v1 |
|---|---|---|---|---|
| test, 20 fotos × 3 seeds | macro-F1 del lote | 0.475 | 0.389 | −0.086 |
| val, 100 fotos × 3 seeds | macro-F1 del lote | 0.418 | 0.383 | −0.035 |
| val, 100 fotos × 3 seeds | F1 por imagen, promedio | 0.576 | 0.610 | +0.034 |

En test, v2 sin L01 da 0.415. Ninguna corrida tuvo errores del modelo.

La compuerta (`paired_gate` en `loop.py`) compara el F1 por imagen: diferencia de +0.034 con error estándar de 0.016, y promueve si la media menos dos errores estándar es mayor a cero. Aquí queda en +0.003, así que promovió a v2 por un margen mínimo. De las 100 fotos, v2 mejora en 49, empata en 20 y empeora en 31.

Las dos métricas no coinciden. Con la métrica principal del proyecto, macro-F1 del lote, v2 queda abajo de v1 en las mismas 100 fotos de val y también en test. El F1 por imagen premia acertar las clases comunes; el macro-F1 del lote pesa igual a las raras. Con esta corrida no se puede afirmar que v2 sea mejor que v1: lo que muestra es que la decisión de la compuerta depende de la métrica que usa.


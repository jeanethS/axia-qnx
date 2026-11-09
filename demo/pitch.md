# Resultados para el pitch

Todas las corridas son de gpt-4.1-mini, con el mismo modelo, resolución, tope de tokens y política de reintentos dentro de cada experimento. Métrica principal: macro-F1 del lote por seed (`eval.score.macro_f1`), promedio de 3 seeds. "Imágenes con F1 ≥ 0.6" es secundaria. La base constante responde siempre los mismos 4 daños sin ver la foto; es determinista y se mide una vez sobre las mismas imágenes.

## Comparación principal: 20 imágenes de test, 3 seeds

| Experimento | Estado | v1 | v2 | v2 − v1 | v2 sin la lección con más evidencia |
| --- | --- | --- | --- | --- | --- |
| `oai-tpl` (lecciones template) | preregistrado: estaba en main antes de ver test | 0.51 | 0.32 | −0.19 | 0.34 (sin L12) |
| `oai-llm` (lecciones LLM) | agregado después del smoke, registrado antes de ver estos resultados | 0.45 | 0.46 | +0.01 | 0.50 (sin L3) |
| `oai-cal` (writer calibrado) | preregistrado antes de correrlo | 0.47 | 0.43 | −0.04 | 0.41 (sin L01) |
| base constante | | 0.36 | | | |

Ninguna v2 mejora a v1 más allá del ruido entre corridas de la misma v1 (0.45 a 0.51). La ablación sugiere qué lección estorba; no lo prueba.

| Sistema | Macro-F1 | Imágenes con F1 ≥ 0.6 | Recall Broken part | Recall Corrosion | Recall Cracked | Recall Dent | Recall Flaking | Recall Missing part | Recall Paint chip | Recall Scratch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base · oai-cal | 0.36 | 65 % | 100 % | 0 % | 0 % | 100 % | 0 % | 100 % | 0 % | 100 % |
| Base · oai-llm | 0.36 | 65 % | 100 % | 0 % | 0 % | 100 % | 0 % | 100 % | 0 % | 100 % |
| Base · oai-tpl | 0.36 | 65 % | 100 % | 0 % | 0 % | 100 % | 0 % | 100 % | 0 % | 100 % |
| v1 · oai-cal | 0.47 | 38 % | 22 % | 56 % | 50 % | 69 % | 0 % | 20 % | 27 % | 83 % |
| v2-calibrado · oai-cal | 0.43 | 55 % | 29 % | 67 % | 17 % | 67 % | 0 % | 20 % | 13 % | 83 % |
| v1 · oai-llm | 0.45 | 45 % | 24 % | 44 % | 50 % | 67 % | 0 % | 20 % | 13 % | 83 % |
| v2-LLM · oai-llm | 0.46 | 42 % | 24 % | 56 % | 50 % | 62 % | 0 % | 20 % | 13 % | 78 % |
| v1 · oai-tpl | 0.51 | 48 % | 24 % | 67 % | 50 % | 64 % | 0 % | 20 % | 40 % | 89 % |
| v2-template · oai-tpl | 0.32 | 37 % | 29 % | 11 % | 0 % | 57 % | 0 % | 40 % | 7 % | 81 % |
| v2-calibrado · oai-cal sin L01 | 0.41 | 42 % | 22 % | 67 % | 17 % | 60 % | 0 % | 33 % | 7 % | 78 % |
| v2-LLM · oai-llm sin L3 | 0.50 | 48 % | 14 % | 67 % | 50 % | 74 % | 17 % | 27 % | 20 % | 78 % |
| v2-template · oai-tpl sin L12 | 0.34 | 42 % | 20 % | 11 % | 33 % | 55 % | 0 % | 20 % | 13 % | 81 % |

## Exploratorio: 60 imágenes de test, 3 seeds

Se corrió después de ver los resultados de 20, para bajar el ruido de v1 contra la base. No reemplaza a la comparación principal.

| Sistema | Macro-F1 | Imágenes con F1 ≥ 0.6 | Recall Broken part | Recall Corrosion | Recall Cracked | Recall Dent | Recall Flaking | Recall Missing part | Recall Paint chip | Recall Scratch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base · oai-llm60 | 0.37 | 72 % | 100 % | 0 % | 0 % | 100 % | 0 % | 100 % | 0 % | 100 % |
| Base · oai-tpl60 | 0.37 | 72 % | 100 % | 0 % | 0 % | 100 % | 0 % | 100 % | 0 % | 100 % |
| v1 · oai-llm60 | 0.45 | 52 % | 28 % | 52 % | 30 % | 87 % | 0 % | 28 % | 10 % | 80 % |
| v2 · oai-llm60 | 0.47 | 53 % | 24 % | 57 % | 27 % | 87 % | 0 % | 43 % | 20 % | 76 % |
| v1 · oai-tpl60 | 0.43 | 47 % | 27 % | 52 % | 30 % | 83 % | 0 % | 19 % | 8 % | 76 % |
| v2 · oai-tpl60 | 0.40 | 44 % | 29 % | 38 % | 27 % | 76 % | 0 % | 39 % | 0 % | 54 % |
| v2 · oai-llm60 sin L1 | 0.44 | 49 % | 28 % | 43 % | 30 % | 81 % | 0 % | 28 % | 12 % | 72 % |
| v2 · oai-tpl60 sin L03 | 0.43 | 47 % | 33 % | 43 % | 37 % | 76 % | 0 % | 46 % | 0 % | 62 % |

## Qué no se midió y qué falló

- Costo y tokens: `loop.py` no los instrumenta; el dashboard dice "no medido".
- Fallos que cuentan como predicción vacía y siguen en el denominador: `oai-llm` v2, `Car damages 1066.png` seed 2 (ValidationError); `oai-cal` v1 en dev, `Car damages 1062.png` seed 2 (ValidationError).
- Intervenciones humanas: ninguna dentro de las corridas. Las corridas de 60 se reiniciaron una vez desde cero al cambiar a la key del hackathon; los archivos parciales se borraron sin mirar sus resultados, y la key inválida no produjo predicciones.
- gpt-5.4-mini (#47) es exploratorio y no está en main.

## Exploración: autos sin daño

Preregistrada antes de bajar las fotos (`artifacts/limpios/`). 20 autos sin daño, gpt-4.1-mini, 1 seed. Porcentaje de fotos donde el inspector inventa al menos un daño:

| Control sin ver la foto | v1 | v2-template | v2-LLM | v2-calibrado |
|---|---|---|---|---|
| 100 % | 55 % | 40 % | 55 % | 35 % |

El daño inventado casi siempre es Scratch. El control falla en todas: por eso su 65 % de success en el set principal no significa que vea. v1 inventa rayones en la mitad de los autos limpios. Las diferencias entre versiones son de 3 a 4 fotos con 1 seed, dentro del ruido.

## Exploración: fine-tuning

El fine-tuning de gpt-4.1-mini por API no se pudo correr: OpenAI ya no acepta jobs nuevos (403). Se entrenó un LoRA local de Qwen3-VL-2B en la Mac (`artifacts/lora-mlx/`), preregistrado antes de evaluarlo. En las 20 fotos de test: base 0.245 de macro-F1, LoRA 0.362, control 0.36. El LoRA colapsó a la respuesta del control en las 20 fotos: aprendió la clase más frecuente, no a ver. Reentrenar un modelo chico con 360 fotos y una época no le gana a no ver la foto.

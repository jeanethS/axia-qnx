# Deus ex machina: inspector que aprende

Español · [English](README.en.md)

Un inspector de daños en fotos de autos que aprende de sus propios errores sin reentrenar el modelo: escribe lecciones a partir de lo que falló, arma una versión nueva y la mide contra la anterior en fotos que nunca vio. Hecho en el Kavak x OpenAI x Primero AI Hackathon, 9 de noviembre de 2026, CDMX.

![El loop: v1 inspecciona, el auditor escribe lecciones en dev, el builder arma v2, el evaluador compara en test y v2 pasa a ser el nuevo v1](docs/assets/loop.gif)

## Resultados

![Macro-F1 en 20 fotos de test, 3 seeds: base constante 0.36; template v1 0.51 y v2 0.32; LLM v1 0.45 y v2 0.46; calibrado v1 0.47 y v2 0.43](docs/assets/resultados-20.png)

- Comparación principal, la que fijamos en [docs/preregistro-v2.md](docs/preregistro-v2.md): 20 fotos de test, 3 seeds, gpt-4.1-mini.
- v1 le gana en macro-F1 a una base constante que siempre responde los mismos 4 daños sin ver la foto.
- Ninguna v2 mejora a v1 más allá del ruido entre corridas. Con el writer calibrado, las fotos con F1 ≥ 0.6 pasan de 38 % a 55 %, pero el macro-F1 baja de 0.47 a 0.43.
- Se muestran todas las versiones, ganen o pierdan. Detalle, fallos y lo que no se midió: [demo/pitch.md](demo/pitch.md).

Exploración posterior, no preregistrada: con 60 fotos de test el margen de v1 sobre la base se achica (0.43 y 0.45 contra 0.37). [Gráfica](docs/assets/resultados-60.png) y [captura del dashboard](docs/assets/dashboard-60.png).

## Cómo funciona

1. `inspector/run.py` (`inspect_image`) manda la foto a un modelo de visión con el prompt de `versions/v1/` y regresa daños validados contra una lista cerrada de 8 clases, con precio de la tabla de dev.
2. `eval/score.py` (`macro_f1`) mide contra las etiquetas: macro-F1 por clase, recall por clase, consistencia entre seeds y una base constante.
3. `learn/audit.py` (`audit`) compara los errores de v1 en dev y escribe lecciones con su evidencia. Si le llega una imagen de test, falla.
4. `build/generate.py` (`generate_from_template`) arma v2 con esas lecciones, y `ablate_files` quita una para medir si ayudaba.
5. `loop.py` (`run`) corre todo en orden y escribe `runs/{tag}-{versión}-{split}.jsonl`. `demo/report.py` arma la vista de resultados.

Dev y test se separan por hash del nombre de la imagen (`data/build.py`): 60 % dev, 40 % test, fijo desde antes de la primera corrida.

## Lo mínimo

Prerequisitos: Python 3.11 o más nuevo y [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run hf download DrBimmer/car-parts-and-damage-dataset --repo-type dataset \
  --include "Car parts dataset/*" --local-dir data/raw
cp .env.example .env   # pon tu OPENAI_API_KEY
uv run python loop.py --dev-n 5 --test-n 5 --seeds 1 --tag prueba
uv run python demo/report.py --runs runs --out demo
```

Sin key de OpenAI se puede usar un modelo local compatible:
`OPENAI_BASE_URL=http://localhost:11434/v1 INSPECTOR_MODEL=qwen3-vl:2b-instruct uv run python loop.py ...`

Opciones del loop: `--dev-n`, `--test-n`, `--seeds`, `--rounds`, `--model`, `--tag` y `--writer template|llm|calibrated`.

## Estructura

| Ruta | Qué hay |
|---|---|
| `inspector/` | inspector de visión y precios |
| `eval/` | métricas y base constante |
| `learn/` | auditor y writers de lecciones |
| `build/` | builder de versiones y ablación |
| `data/` | etiquetas, split y tabla de precios ([data/README.md](data/README.md)) |
| `runs/` | corridas reales |
| `versions/` | prompts por versión y estándares de lecciones |
| `demo/` | vista de resultados |
| `finetune/` | extra: LoRA de Qwen3-VL en Colab, fuera de la comparación v1 contra v2 |
| `docs/` | spec, arquitectura, ADRs y preregistro |

## Tests

```bash
uv run pytest -q
```

## Datos

*Car parts and car damages*, de Humans in the Loop, licencia CC0.

## Equipo

Gio ([@G10hdz](https://github.com/G10hdz)), Jeaneth ([@jeanethS](https://github.com/jeanethS)), Syd ([@syndeldebby](https://github.com/syndeldebby)) y Joahan ([@JoahanMorales](https://github.com/JoahanMorales)).

## Créditos

El repo se pulió con la skill `pulir-repo` y el explainer de `docs/hackaton-loop/` se hizo con [legibify](https://github.com/G10hdz/legibify), las dos de Gio.

# Deus ex machina: inspector que aprende

Español · [English](README.en.md)

Un inspector de daños en fotos de autos que aprende de sus propios errores sin reentrenar el modelo: escribe lecciones a partir de lo que falló, arma una versión nueva y la mide contra la anterior en fotos que nunca vio. Hecho en el Kavak x OpenAI x Primero AI Hackathon, 9 de noviembre de 2026, CDMX.

![El loop: v1 inspecciona, el auditor escribe lecciones en dev, el builder arma v2, el evaluador compara en test y v2 pasa a ser el nuevo v1](docs/assets/loop.gif)

## Demo en línea

- Página del proyecto, pensada para teléfono: https://inspector-que-aprende.vercel.app
- AXIA para el dueño, con escaneo 3D y desglose del aprendizaje: https://axia-app.169.58.159.184.sslip.io
- App de inspección: https://inspector-que-aprende-live.vercel.app. Es un despliegue provisional de `inspector/ui.py`, sin login; solo inspecciona mientras el proyecto de Vercel tenga una `OPENAI_API_KEY` vigente.

## Para quién

Dos usuarios, un mismo flujo:

```mermaid
flowchart LR
    D[Dueño del auto] -->|fotos con su teléfono| I[Inspector]
    I -->|rango estimado sobre la cotización| D
    D -->|agenda| M[Mecánico en la inspección]
    I -->|dictamen leído en voz| M
    M -->|confirma o corrige por voz| F[Dictamen final]
    F -->|diferencia contra lo estimado| L[Lecciones para la siguiente versión]
    L --> I
```

- El dueño estima antes de ir: [docs/journey-dueno.md](docs/journey-dueno.md). `demo/escaneo.py` junta varias fotos en un dictamen y da un rango sobre la cotización.
- El mecánico confirma en la inspección: [docs/journey-mecanico.md](docs/journey-mecanico.md). `demo/voz.py` lee el dictamen y aplica sus correcciones habladas.
- Las correcciones se guardan, pero todavía no alimentan al auditor. Esa parte del diagrama es el siguiente paso, no algo medido.

```bash
uv run python demo/escaneo.py --cotizacion 250000 frente.jpg lado.jpg --voz
uv run python inspector/run.py --image foto.jpg --local-first | uv run python demo/voz.py --play
uv run python demo/voz.py --json dictamen.json --corrige "quita la placa, te faltó un rayón en la puerta delantera"
```

`--local-first` intenta primero un modelo local en Ollama y, si falla, usa el de la nube. La voz usa ElevenLabs con `ELEVENLABS_API_KEY`; sin key, la voz del sistema en macOS.

## Resultados

![Macro-F1 en 20 fotos de test, 3 seeds: base constante 0.36; template v1 0.51 y v2 0.32; LLM v1 0.45 y v2 0.46; calibrado v1 0.47 y v2 0.43](docs/assets/resultados-20.png)

- Comparación principal, la que fijamos en [docs/preregistro-v2.md](docs/preregistro-v2.md): 20 fotos de test, 3 seeds, gpt-4.1-mini.
- v1 le gana en macro-F1 a una base constante que siempre responde los mismos 4 daños sin ver la foto.
- Ninguna v2 mejora a v1 más allá del ruido entre corridas. Con el writer calibrado, las fotos con F1 ≥ 0.6 pasan de 38 % a 55 %, pero el macro-F1 baja de 0.47 a 0.43.
- Se muestran todas las versiones, ganen o pierdan. Detalle, fallos y lo que no se midió: [demo/pitch.md](demo/pitch.md).

Exploración posterior, no preregistrada: con 60 fotos de test el margen de v1 sobre la base se achica (0.43 y 0.45 contra 0.37). [Gráfica](docs/assets/resultados-60.png) y [captura del dashboard](docs/assets/dashboard-60.png).

Extras exploratorios, fuera de la comparación principal:

- [artifacts/limpios/](artifacts/limpios/): falsas alarmas en 20 autos sin daño. El control inventa daños en el 100 %, v1 en el 55 % y v2-calibrado en el 35 %. 1 seed, diferencias dentro del ruido.
- [artifacts/lora-mlx/](artifacts/lora-mlx/): LoRA local de Qwen3-VL-2B. Colapsó a la respuesta del control (0.362 contra 0.36), no aprendió a ver. El fine-tuning de OpenAI por API respondió 403.
- [docs/prueba-real.md](docs/prueba-real.md): cómo probar con autos reales. Ninguna se ha corrido.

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
| `demo/` | vista de resultados, app de inspección, voz (`voz.py`) y escaneo del dueño (`escaneo.py`) |
| `web/` | página estática del proyecto |
| `api/` | entrada de Vercel para la app de inspección |
| `finetune/` | extra: LoRA de Qwen3-VL en Colab, fuera de la comparación v1 contra v2 |
| `docs/` | spec, arquitectura, ADRs, preregistro y journeys de los dos usuarios |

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

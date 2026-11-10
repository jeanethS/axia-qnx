# Deus ex machina: an inspector that learns

[Español](README.md) · English

A car damage inspector for photos that learns from its own mistakes without retraining the model. It writes lessons from what it got wrong, builds a new version, and measures it against the previous one on photos it never saw. Built at the Kavak x OpenAI x Primero AI Hackathon, November 9, 2026, Mexico City.

![The loop: v1 inspects, the auditor writes lessons on dev, the builder makes v2, the evaluator compares on test, and v2 becomes the new v1](docs/assets/loop.gif)

## Live demo

- AXIA for car owners: https://axia-app.169.58.159.184.sslip.io. Guided photos from a phone, a per-part report, an estimated range on top of the quote, dent measurement from a 3D scan, and the breakdown of how the system learned. It runs on a self-hosted server ([docs/despliegue-axia.md](docs/despliegue-axia.md)).
- Inspector app, with chat about the report: https://axia.169.58.159.184.sslip.io. The page is published, but its Vercel backend has no key configured, so it does not inspect online. It does locally: `uv run python -m inspector.ui --port 8765`.
- Project page, built for phones: https://inspector-que-aprende.vercel.app

None of them has accounts or login. They are hackathon prototypes, not a Kavak product.

## Who it is for

Two users, one flow. The car owner photographs the car and gets an estimated range on top of the online quote ([docs/journey-dueno.md](docs/journey-dueno.md), `demo/escaneo.py`). The mechanic hears the report during the inspection and confirms or corrects it by voice ([docs/journey-mecanico.md](docs/journey-mecanico.md), `demo/voz.py`). Corrections are stored but do not feed the auditor yet.

## Results

![Macro-F1 on 20 test photos, 3 seeds: constant baseline 0.36; template v1 0.51 and v2 0.32; LLM v1 0.45 and v2 0.46; calibrated v1 0.47 and v2 0.43](docs/assets/resultados-20.png)

- Main comparison, fixed in advance in [docs/preregistro-v2.md](docs/preregistro-v2.md): 20 test photos, 3 seeds, gpt-4.1-mini.
- v1 beats, on macro-F1, a constant baseline that always answers the same 4 damage types without looking at the photo.
- No v2 improves on v1 beyond run-to-run noise. With the calibrated writer, photos with F1 ≥ 0.6 go from 38 % to 55 %, but macro-F1 drops from 0.47 to 0.43.
- Every version is shown, win or lose. Details, failures and what was not measured: [demo/pitch.md](demo/pitch.md).

Later exploration, not pre-registered: with 60 test photos the margin of v1 over the baseline shrinks (0.43 and 0.45 vs 0.37). [Chart](docs/assets/resultados-60.png) and [dashboard screenshot](docs/assets/dashboard-60.png).

Exploratory extras, outside the main comparison:

- [artifacts/limpios/](artifacts/limpios/): false alarms on 20 cars without damage. The control invents damage on 100 %, v1 on 55 % and calibrated v2 on 35 %. 1 seed, differences within noise.
- [artifacts/lora-mlx/](artifacts/lora-mlx/): local LoRA of Qwen3-VL-2B. It collapsed to the control answer (0.362 vs 0.36) and did not learn to see. OpenAI's fine-tuning API returned 403.
- [docs/prueba-real.md](docs/prueba-real.md): how to test on real cars (Spanish). None has been run.

## How it works

1. `inspector/run.py` (`inspect_image`) sends the photo to a vision model with the prompt in `versions/v1/` and returns damages validated against a closed list of 8 classes, priced from the dev price table.
2. `eval/score.py` (`macro_f1`) scores against the labels: per-class macro-F1, per-class recall, consistency across seeds, and a constant baseline.
3. `learn/audit.py` (`audit`) compares v1's mistakes on dev and writes lessons with their evidence. It fails if a test image reaches it.
4. `build/generate.py` (`generate_from_template`) builds v2 from those lessons, and `ablate_files` removes one to check whether it helped.
5. `loop.py` (`run`) runs everything in order and writes `runs/{tag}-{version}-{split}.jsonl`. `demo/report.py` builds the results view.

Dev and test are split by a hash of the image name (`data/build.py`): 60 % dev, 40 % test, fixed before the first run.

## Quickstart

Requires Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run hf download DrBimmer/car-parts-and-damage-dataset --repo-type dataset \
  --include "Car parts dataset/*" --local-dir data/raw
cp .env.example .env   # add your OPENAI_API_KEY
uv run python loop.py --dev-n 5 --test-n 5 --seeds 1 --tag test
uv run python demo/report.py --runs runs --out demo
```

Docs, code comments and prompts are in Spanish.

## Data

*Car parts and car damages* by Humans in the Loop, CC0.

## Team

Gio ([@G10hdz](https://github.com/G10hdz)), Jeaneth ([@jeanethS](https://github.com/jeanethS)), Syd ([@syndeldebby](https://github.com/syndeldebby)) and Joahan ([@JoahanMorales](https://github.com/JoahanMorales)).

## Credits

The repo was polished with Gio's `pulir-repo` skill, and the explainer in `docs/hackaton-loop/` was made with [legibify](https://github.com/G10hdz/legibify), also by Gio.

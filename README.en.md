# Deus ex machina: an inspector that learns

[Español](README.md) · English

A car damage inspector for photos that learns from its own mistakes without retraining the model. It writes lessons from what it got wrong, builds a new version, and measures it against the previous one on photos it never saw. Built at the Kavak x OpenAI x Primero AI Hackathon, November 9, 2026, Mexico City.

![The loop: v1 inspects, the auditor writes lessons on dev, the builder makes v2, the evaluator compares on test, and v2 becomes the new v1](docs/assets/loop.gif)

## Results

![Macro-F1 on 60 test photos: constant baseline 0.37, v1 0.43 and 0.45, v2 0.40 and 0.47](docs/assets/resultados-60.png)

- v1 beats, on macro-F1, a constant baseline that always answers the same 4 damage types without looking at the photo.
- Lessons do not clearly improve on v1 yet: the difference stays within run-to-run noise (±0.06).
- With the calibrated writer (`--writer calibrated`), photos with F1 ≥ 0.6 go from 38 % to 55 % without losing macro-F1 (20 test photos).
- What we would present was written down before looking at test: [docs/preregistro-v2.md](docs/preregistro-v2.md). Every version is shown, win or lose.

Full tables: [demo/resultados/](demo/resultados/) and a [dashboard screenshot](docs/assets/dashboard-60.png). Every run is in `runs/`, with no human intervention.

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

# TASKS · stateless backlog

State lives on the `claims` branch (`uak status`); this file holds only tasks. Spec: `docs/spec.md`, `docs/architecture.md`, `IDEA.md`.
Python con uv. Tests en `tests/`. Agentes con Strands Agents (`strands-agents[openai]`, `OpenAIModel`, salida estructurada con Pydantic): https://strandsagents.com. Toda llamada al modelo pasa por una interfaz con Fake (`core/fakes.py`).

## HACK-001 · Esqueleto Python que corre tests

- **Type:** setup
- **Priority:** P0
- **Estimate:** 15 min
- **Rubric / Spec:** C1 · `docs/architecture.md`
- **Depends on:** None
- **Paths:** pyproject.toml, uv.lock, .env.example, core/__init__.py, tests/__init__.py, tests/test_smoke.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `uv sync` instala openai, pillow, opencv-python-headless, pytest, kaggle
  - `.env.example` lista `OPENAI_API_KEY`, `KAGGLE_USERNAME`, `KAGGLE_KEY` sin valores
- **Tests:** imports_core_package
- **Verify:** `uv run pytest -q tests/test_smoke.py`
- **Next step:** `pyproject.toml` ya existe desde el plan; `uv lock`, `core/__init__.py` y el smoke test

## HACK-002 · Contratos JSON, fixtures y Fake del modelo

- **Type:** contract
- **Priority:** P0
- **Estimate:** 30 min
- **Rubric / Spec:** C3 · `docs/architecture.md` §Contratos
- **Depends on:** None
- **Paths:** core/schemas.py, core/fakes.py, core/taxonomy.py, tests/fixtures/, tests/test_schemas.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `core/taxonomy.py`: las 21 piezas y 8 daños del dataset como listas cerradas
  - modelos Pydantic `Finding`, `InspectionResult`, `Lesson`, `RunLine` (los usa `structured_output` de Strands)
  - `FakeVisionClient` regresa respuestas fijas desde `tests/fixtures/`
- **Tests:** rejects_damage_outside_taxonomy, rejects_part_outside_taxonomy, run_line_has_required_fields, lesson_requires_evidence_ids
- **Verify:** `uv run pytest -q tests/test_schemas.py`
- **Next step:** copiar los ejemplos JSON de `docs/architecture.md` a `tests/fixtures/`

## HACK-003 · Dataset de daños con split fijo

- **Type:** spike
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `docs/spec.md` §Datos, §Split
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** data/build.py, data/split.json, data/labels.jsonl, data/README.md, tests/test_build.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - baja `humansintheloop/car-parts-and-car-damages` a `data/raw/` (ignorado en git)
  - `labels.jsonl`: una línea por imagen de daño con las clases presentes según sus polígonos
  - `split.json`: 60/40 dev/test por hash del nombre de archivo, versionado
- **Tests:** extracts_damage_classes_from_polygons, assigns_split_deterministically, never_puts_same_image_in_both_splits
- **Verify:** `uv run pytest -q tests/test_build.py`
- **Next step:** `kaggle datasets download humansintheloop/car-parts-and-car-damages -p data/raw --unzip` y ver el formato de anotación

## HACK-004 · Evaluador y log de corridas

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C3 · `docs/spec.md` §Métricas
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** eval/__init__.py, eval/score.py, eval/config.py, tests/test_score.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - macro-F1 multietiqueta por imagen y recall por clase
  - tasa de cambio entre corridas de la misma imagen
  - MAE en MXN sobre filas de precio test
  - escribe una línea por imagen en `runs/<run_id>.jsonl`
  - `eval/config.py`: modelo, resolución, tope de tokens, semillas, umbral 0.6, iguales para toda versión
- **Tests:** macro_f1_is_one_for_exact_match, macro_f1_penalizes_missed_damage, flip_rate_is_zero_for_identical_runs, price_mae_ignores_dev_rows, writes_run_line_with_required_fields
- **Verify:** `uv run pytest -q tests/test_score.py`
- **Next step:** escribir los 5 tests con casos a mano y verlos fallar

## HACK-005 · Inspector v1 con precio

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `IDEA.md` paso 1
- **Depends on:** None
- **Uses contract:** HACK-002, HACK-006
- **Paths:** inspector/__init__.py, inspector/run.py, inspector/pricing.py, versions/v1/, tests/test_inspector.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `inspector/run.py --version v1 --image X` regresa `InspectionResult` en JSON
  - inspector como `strands.Agent` con `OpenAIModel`; si en 15 min no se logra pasar la imagen por Strands, `VisionClient` llama al SDK de OpenAI directo y se anota en `docs/codex.md`
  - precio desde filas dev de `precios.csv`; si no existe la fila, el modelo propone y se marca `price_source: propuesto`
  - recibe `estandar.json` opcional y lo mete al prompt
- **Tests:** returns_only_taxonomy_parts_and_damages, prices_from_dev_table_when_row_exists, proposes_price_when_row_missing, never_reads_test_price_rows, includes_standard_lessons_in_prompt
- **Verify:** `uv run pytest -q tests/test_inspector.py`
- **Next step:** interfaz `VisionClient` con `FakeVisionClient` de HACK-002 y prompt en `versions/v1/prompt.md`

## HACK-006 · Tabla de precios con split

- **Type:** feature
- **Priority:** P0
- **Estimate:** 30 min
- **Rubric / Spec:** C1 · `docs/spec.md` §Datos
- **Depends on:** None
- **Paths:** data/precios.csv, data/prices.py, tests/test_prices.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - unas 60 filas `pieza, daño, costo_mxn, fuente` con piezas y daños de la taxonomía
  - split 70/30 dev/test por hash de `pieza|daño`
- **Tests:** splits_rows_70_30_deterministically, dev_view_hides_test_rows, every_row_uses_taxonomy
- **Verify:** `uv run pytest -q tests/test_prices.py`
- **Next step:** escribir el CSV con costos aproximados de reparación en MX y la fuente por fila

## HACK-007 · Auditor que escribe lecciones

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `IDEA.md` pasos 2-3
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** learn/__init__.py, learn/audit.py, versions/estandar.json, tests/test_audit.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - auditor como `strands.Agent` con `structured_output(Lesson)`
  - con predicción + etiquetas dev, propone lecciones `detect` (daño omitido o inventado) y `price` (error de precio)
  - fusiona en `estandar.json` sin duplicar y respetando el tope de 2k tokens
- **Tests:** writes_lesson_for_missed_damage, writes_price_lesson_for_large_error, rejects_lesson_citing_test_id, keeps_standard_under_token_cap
- **Verify:** `uv run pytest -q tests/test_audit.py`
- **Next step:** test `rejects_lesson_citing_test_id` primero; es la regla que el jurado va a preguntar

## HACK-008 · Builder que genera v2 y ablación

- **Type:** feature
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `docs/spec.md` §Entregables 3
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** build/__init__.py, build/generate.py, versions/v2/, tests/test_generate.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - builder como `strands.Agent`; escribe solo con un `@tool` que rechaza rutas fuera de `versions/v2/`
  - lee `estandar.json` y genera `versions/v2/prompt.md`, `checklist.md`, `price_rules.md`
  - `--ablate L07` genera una variante con esa lección cambiada por texto neutro del mismo largo
  - el LLM solo puede escribir dentro de `versions/v2/`
- **Tests:** generates_v2_prompt_with_lessons, ablation_replaces_lesson_with_neutral_text_same_length, refuses_to_write_outside_versions_v2
- **Verify:** `uv run pytest -q tests/test_generate.py`
- **Next step:** escribir la ablación primero, es determinista y no necesita modelo

## HACK-009 · Loop completo: v1, rondas dev, v2, ablación

- **Type:** integration
- **Priority:** P0
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C3 · `docs/spec.md` §Reglas de evaluación
- **Depends on:** HACK-003, HACK-004, HACK-005, HACK-007, HACK-008
- **Paths:** loop.py, tests/test_loop.py, runs/
- **Freeze-Allowed:** no
- **Acceptance:**
  - `uv run python loop.py --rounds 2 --seeds 3` corre v1 en test, rondas en dev, genera v2, corre v2 en test y la ablación
  - con el Fake, el loop corre de punta a punta sin red
  - el auditor nunca recibe ids de test
- **Tests:** runs_v1_and_v2_with_same_budget, audit_receives_only_dev_ids, writes_runs_for_every_seed
- **Verify:** `uv run pytest -q tests/test_loop.py`
- **Next step:** armar el loop contra los Fakes y luego una corrida real con 20 imágenes

## HACK-010 · Reporte de demo desde runs

- **Type:** feature
- **Priority:** P0
- **Estimate:** 40 min
- **Rubric / Spec:** C4 · `IDEA.md` pasos 2-6
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** demo/report.py, demo/template.html, tests/test_report.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - Recipe: dashboard · Hero: barra v1 vs v2 en macro-F1 con rango de corridas
  - lee `runs/*.jsonl`, muestra caso demo (falla, lección, v2), media y rango por versión, delta de ablación, costo
  - genera `demo/report.html` sin servidor
- **Tests:** aggregates_mean_and_range_per_version, shows_ablation_delta, ignores_dev_rows_in_headline
- **Verify:** `uv run pytest -q tests/test_report.py`
- **Next step:** fixture de `runs/` falsa y el agregado primero

## HACK-011 · Registro de Codex, guion y entrega

- **Type:** demo
- **Priority:** P0
- **Estimate:** 30 min
- **Rubric / Spec:** C2, C4
- **Depends on:** HACK-009
- **Paths:** docs/codex.md, docs/pitch.md, README.md
- **Freeze-Allowed:** yes
- **Acceptance:**
  - `docs/codex.md`: una línea por momento en que Codex construyó o arregló algo
  - `docs/pitch.md`: guion de 3 min con los números reales de `runs/`
  - README con cómo correr el loop y el reporte
- **Test-First:** no (docs)
- **Verify:** `test -s docs/codex.md && test -s docs/pitch.md`
- **Next step:** juntar desde ahora cada uso de Codex en `docs/codex.md`

## HACK-012 · Video a cuadros con consistencia

- **Type:** feature
- **Priority:** P1
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `IDEA.md` paso 7
- **Depends on:** None
- **Uses contract:** HACK-002, HACK-005
- **Paths:** inspector/video.py, tests/test_video.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - saca 1 cuadro por segundo con ffmpeg u OpenCV y descarta borrosos (varianza del laplaciano)
  - pasa cada cuadro por el inspector y reporta consistencia del mismo daño entre cuadros
- **Tests:** extracts_one_frame_per_second, drops_blurry_frames, reports_consistency_across_frames
- **Verify:** `uv run pytest -q tests/test_video.py`
- **Next step:** generar un video sintético de 3 s en el test con OpenCV

## HACK-013 · Escaneo LiDAR en vivo

- **Type:** demo
- **Priority:** P2
- **Estimate:** 30 min
- **Rubric / Spec:** C4 · `IDEA.md` paso 8
- **Depends on:** None
- **Paths:** docs/lidar.md, demo/lidar/
- **Freeze-Allowed:** yes
- **Acceptance:**
  - escaneo de un auto real con iPhone Pro (Scaniverse o Polycam), exportado a GLB en `demo/lidar/`
  - `docs/lidar.md`: cómo se tomó y qué lección de v2 lo pidió
- **Test-First:** no (captura física, sin eval)
- **Verify:** `ls demo/lidar/*.glb && test -s docs/lidar.md`
- **Next step:** confirmar quién trae iPhone Pro

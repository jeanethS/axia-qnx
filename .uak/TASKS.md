# TASKS · stateless backlog

State lives on the `claims` branch (`uak status`); this file holds only tasks. Spec: `docs/spec.md`, `docs/architecture.md`, `IDEA.md`.
Python con uv. Tests en `tests/`. Agentes con Strands Agents (`strands-agents[openai]`, `OpenAIModel`, salida estructurada con Pydantic): https://strandsagents.com. Toda llamada al modelo pasa por una interfaz con Fake (`core/fakes.py`).

Responsables (`IDEA.md` §10): **Gio** evals y fine-tuning · **Syd** pitch, frontend y landing · **Jeaneth** el resto · **Joahan** LiDAR. Cada tarea dice su `Human:`; el agente de esa persona la toma primero. Todo lo que toque métricas o el evaluador se confirma con Gio antes de implementar.
Recorte si no da el tiempo, en este orden: HACK-013 → HACK-014 → HACK-015 → HACK-012.

## HACK-001 · Esqueleto Python que corre tests

- **Type:** setup
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 15 min
- **Rubric / Spec:** C1 · `docs/architecture.md`
- **Depends on:** None
- **Paths:** pyproject.toml, uv.lock, .env.example, core/__init__.py, tests/__init__.py, tests/test_smoke.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `uv sync` instala strands-agents[openai], openai, pydantic, pillow, opencv-python-headless, kaggle, huggingface_hub, python-dotenv y pytest
  - `.env.example` lista `OPENAI_API_KEY`, `KAGGLE_USERNAME`, `KAGGLE_KEY` sin valores
- **Tests:** imports_core_package
- **Verify:** `uv run pytest -q tests/test_smoke.py`
- **Next step:** `pyproject.toml` ya existe desde el plan; agregar `huggingface_hub`, `uv lock`, `core/__init__.py` y el smoke test

## HACK-002 · Contratos JSON, fixtures y Fake del modelo

- **Type:** contract
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 30 min
- **Rubric / Spec:** C3, C4 · `docs/architecture.md` §Contratos
- **Depends on:** None
- **Paths:** core/schemas.py, core/fakes.py, core/taxonomy.py, tests/fixtures/, tests/test_schemas.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `core/taxonomy.py`: las 21 piezas y 8 daños del dataset como listas cerradas
  - modelos Pydantic `Finding`, `InspectionResult`, `Lesson`, `RunLine` (los usa `structured_output` de Strands)
  - `RunLine` incluye `human_intervention: str | None` (null = todo lo hizo el sistema; si no, qué hizo el equipo y en qué paso), además de los campos de `docs/architecture.md`
  - `FakeVisionClient` regresa respuestas fijas desde `tests/fixtures/`
- **Tests:** rejects_damage_outside_taxonomy, rejects_part_outside_taxonomy, run_line_has_required_fields, run_line_records_human_intervention, lesson_requires_evidence_ids
- **Verify:** `uv run pytest -q tests/test_schemas.py`
- **Next step:** copiar los ejemplos JSON de `docs/architecture.md` a `tests/fixtures/` y agregar `human_intervention: null` a la línea de corrida

## HACK-003 · Dataset de daños con split fijo

- **Type:** spike
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `docs/spec.md` §Datos, §Split
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** data/build.py, data/split.json, data/labels.jsonl, data/README.md, tests/test_build.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - baja `humansintheloop/car-parts-and-car-damages` a `data/raw/` (ignorado en git); si Kaggle falla, el espejo HF `DrBimmer/car-parts-and-damage-dataset` (carpeta `Car parts dataset`, validar con `meta.json`)
  - `labels.jsonl`: una línea por imagen de daño con las clases presentes según sus polígonos
  - `split.json`: 60/40 dev/test con la regla `sha256(nombre)[:8] % 100 < 60 → dev`, la misma que `finetune/export_dataset.py`, versionado antes de la primera corrida
  - Gio confirma el split antes de que se use en una corrida
- **Tests:** extracts_damage_classes_from_polygons, assigns_split_deterministically, never_puts_same_image_in_both_splits, matches_finetune_split_rule
- **Verify:** `uv run pytest -q tests/test_build.py`
- **Next step:** `kaggle datasets download humansintheloop/car-parts-and-car-damages -p data/raw --unzip` y ver el formato de anotación

## HACK-004 · Evaluador y log de corridas (Gio)

- **Type:** feature
- **Priority:** P0
- **Human:** Gio
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C3, C4 · `docs/spec.md` §Métricas, §Reglas de evaluación
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** eval/__init__.py, eval/score.py, eval/config.py, tests/test_score.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - Gio escribe o aprueba los casos a mano de `tests/test_score.py` antes de implementar: el agente le explica qué mide cada test y ella decide
  - macro-F1 multietiqueta por imagen y recall por clase
  - consistencia: tasa de cambio de etiquetas entre corridas de la misma imagen y dispersión del descuento total
  - MAE en MXN solo sobre filas de precio test
  - escribe una línea `RunLine` por imagen en `runs/<run_id>.jsonl`, con `human_intervention`
  - `eval/config.py`: modelo, resolución, tope de tokens, semillas y umbral 0.6, iguales para toda versión
  - ya integrado, `eval/` queda congelado: cualquier cambio a `eval/`, `split.json` o `labels.jsonl` obliga a repetir todas las corridas
- **Tests:** macro_f1_is_one_for_exact_match, macro_f1_penalizes_missed_damage, per_class_recall_counts_missed_damage, flip_rate_is_zero_for_identical_runs, price_mae_ignores_dev_rows, writes_run_line_with_required_fields
- **Verify:** `uv run pytest -q tests/test_score.py`
- **Next step:** sentarse con Gio a escribir los casos a mano y verlos fallar

## HACK-005 · Inspector v1 con precio

- **Type:** feature
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 45 min
- **Rubric / Spec:** C1 · `IDEA.md` paso 1
- **Depends on:** None
- **Uses contract:** HACK-002, HACK-006
- **Paths:** inspector/__init__.py, inspector/run.py, inspector/pricing.py, versions/v1/, tests/test_inspector.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `inspector/run.py --version v1 --image X` regresa `InspectionResult` en JSON con hallazgos, precio por renglón y descuento total
  - inspector como `strands.Agent` con `OpenAIModel`; si en 15 min no se logra pasar la imagen por Strands, `VisionClient` llama al SDK de OpenAI directo y se anota en `docs/codex.md`
  - precio desde filas dev de `precios.csv`; si no existe la fila, el modelo propone y se marca `price_source: propuesto`
  - recibe `estandar.json` opcional y lo mete al prompt
- **Tests:** returns_only_taxonomy_parts_and_damages, prices_from_dev_table_when_row_exists, proposes_price_when_row_missing, never_reads_test_price_rows, includes_standard_lessons_in_prompt
- **Verify:** `uv run pytest -q tests/test_inspector.py`
- **Next step:** interfaz `VisionClient` con `FakeVisionClient` de HACK-002 y prompt en `versions/v1/prompt.md`

## HACK-006 · Tabla de precios con split

- **Type:** feature
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 30 min
- **Rubric / Spec:** C1 · `docs/spec.md` §Datos
- **Depends on:** None
- **Paths:** data/precios.csv, data/prices.py, tests/test_prices.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - unas 60 filas `pieza, daño, costo_mxn, fuente` con piezas y daños de la taxonomía; la fuente dice si es estimación del equipo o dato de un mentor
  - split 70/30 dev/test por hash de `pieza|daño`
- **Tests:** splits_rows_70_30_deterministically, dev_view_hides_test_rows, every_row_uses_taxonomy
- **Verify:** `uv run pytest -q tests/test_prices.py`
- **Next step:** escribir el CSV con costos aproximados de reparación en MX y la fuente por fila

## HACK-007 · Auditor que escribe lecciones

- **Type:** feature
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `IDEA.md` pasos 2-3, §6
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** learn/__init__.py, learn/audit.py, versions/estandar.json, tests/test_audit.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - auditor como `strands.Agent` con `structured_output(Lesson)`
  - con predicción + etiquetas dev, propone lecciones `detect` (daño omitido o inventado) y `price` (error de precio)
  - fusiona en `estandar.json` sin duplicar, con `round` y respetando el tope de 2k tokens
- **Tests:** writes_lesson_for_missed_damage, writes_price_lesson_for_large_error, rejects_lesson_citing_test_id, keeps_standard_under_token_cap
- **Verify:** `uv run pytest -q tests/test_audit.py`
- **Next step:** test `rejects_lesson_citing_test_id` primero; es la regla que el jurado va a preguntar

## HACK-008 · Builder que genera v2 y ablación

- **Type:** feature
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `docs/spec.md` §Los tres entregables (3)
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** build/__init__.py, build/generate.py, versions/v2/, tests/test_generate.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - builder como `strands.Agent`; escribe solo con un `@tool` que rechaza rutas fuera de `versions/v2/`
  - lee `estandar.json` y genera `versions/v2/prompt.md`, `checklist.md`, `price_rules.md`; cada regla generada cita el id de su lección para que la demo señale qué parte cambió
  - `--ablate L07` genera una variante con esa lección cambiada por texto neutro del mismo largo
- **Tests:** generates_v2_prompt_with_lessons, generated_rules_cite_lesson_ids, ablation_replaces_lesson_with_neutral_text_same_length, refuses_to_write_outside_versions_v2
- **Verify:** `uv run pytest -q tests/test_generate.py`
- **Next step:** escribir la ablación primero, es determinista y no necesita modelo

## HACK-009 · Loop completo: v1, rondas dev, v2, ablación

- **Type:** integration
- **Priority:** P0
- **Human:** Jeaneth
- **Estimate:** 45 min
- **Rubric / Spec:** C1, C3 · `docs/spec.md` §Reglas de evaluación
- **Depends on:** HACK-003, HACK-004, HACK-005, HACK-007, HACK-008
- **Paths:** loop.py, tests/test_loop.py, runs/
- **Freeze-Allowed:** no
- **Acceptance:**
  - `uv run python loop.py --rounds 2 --seeds 3` corre v1 en test, rondas en dev, genera v2, corre v2 en test y la ablación
  - con el Fake, el loop corre de punta a punta sin red
  - el auditor nunca recibe ids de test
  - cada paso que hizo una persona queda en `human_intervention`; los pasos automáticos quedan en null
  - Gio revisa la primera corrida real (20 imágenes) antes de la corrida completa
- **Tests:** runs_v1_and_v2_with_same_budget, audit_receives_only_dev_ids, writes_runs_for_every_seed
- **Verify:** `uv run pytest -q tests/test_loop.py`
- **Next step:** armar el loop contra los Fakes y luego una corrida real con 20 imágenes

## HACK-010 · Reporte de demo desde runs (Syd)

- **Type:** feature
- **Priority:** P0
- **Human:** Syd
- **Estimate:** 40 min
- **Rubric / Spec:** C1, C4 · `IDEA.md` pasos 2-6
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** demo/report.py, demo/summary.json, demo/report.html, demo/template.html, tests/test_report.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `demo/report.py` lee `runs/*.jsonl` y escribe `demo/summary.json`: caso demo (falla, lección, v2), media y rango por versión, delta de ablación, recall por clase, costo e intervenciones humanas
  - genera `demo/report.html` sin servidor a partir de `summary.json`
  - el diseño y la forma de construir la página los decide Syd; el agente le pregunta antes de escribir el HTML. Las compuertas de diseño del kit (design lock, design-critic) no aplican
- **Tests:** aggregates_mean_and_range_per_version, shows_ablation_delta, ignores_dev_rows_in_headline, lists_human_interventions
- **Verify:** `uv run pytest -q tests/test_report.py`
- **Next step:** fixture de `runs/` falsa y el agregado a `summary.json` primero; luego hablar con Syd del HTML

## HACK-011 · Pitch, registro de Codex y entrega (Syd)

- **Type:** demo
- **Priority:** P0
- **Human:** Syd
- **Estimate:** 30 min
- **Rubric / Spec:** C2, C4 · `.uak/PROJECT.md` §Demo
- **Depends on:** HACK-009
- **Paths:** docs/codex.md, docs/pitch.md, README.md
- **Freeze-Allowed:** yes
- **Acceptance:**
  - `docs/codex.md`: una línea por momento en que Codex construyó o arregló algo (qué se pidió, qué entregó, qué se corrigió)
  - `docs/pitch.md`: guion de 3:00 según `.uak/PROJECT.md` §Demo con los números reales de `runs/`, y respuestas a "¿cómo aislaron el efecto?" y "¿qué haría fallar la última versión?"
  - README con el problema, cómo correr el loop y el reporte, y el equipo
- **Test-First:** no (docs)
- **Verify:** `test -s docs/codex.md && test -s docs/pitch.md`
- **Next step:** juntar desde ahora cada uso de Codex en `docs/codex.md`

## HACK-012 · Video a cuadros con consistencia

- **Type:** feature
- **Priority:** P1
- **Human:** Jeaneth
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

## HACK-013 · LiDAR: pedir profundidad y escaneo en vivo (Joahan)

- **Type:** feature
- **Priority:** P2
- **Human:** Joahan
- **Estimate:** 45 min
- **Rubric / Spec:** C4 · `IDEA.md` paso 8 · `docs/spec.md` §Después del loop de fotos
- **Depends on:** None
- **Uses contract:** HACK-002
- **Paths:** demo/lidar/, docs/lidar.md, tests/test_lidar.py
- **Freeze-Allowed:** yes
- **Acceptance:**
  - `demo/lidar/needs_depth.py` recibe un `InspectionResult` y marca "pedir profundidad" en los hallazgos `Dent` con confianza menor al umbral (sin llamar al modelo)
  - escaneo de un auto real con iPhone Pro (Scaniverse o Polycam), exportado a GLB en `demo/lidar/`
  - `docs/lidar.md`: cómo se tomó, qué hallazgo lo pidió y que es extra de demo sin eval
- **Tests:** flags_low_confidence_dent_for_depth, ignores_confident_or_non_dent_findings
- **Verify:** `uv run pytest -q tests/test_lidar.py && ls demo/lidar/*.glb && test -s docs/lidar.md`
- **Next step:** confirmar quién trae iPhone Pro y escribir `needs_depth.py` contra un fixture de HACK-002

## HACK-014 · Fine-tuning LoRA de Qwen3-VL-2B como extra (Gio)

- **Type:** feature
- **Priority:** P1
- **Human:** Gio
- **Estimate:** 45 min
- **Rubric / Spec:** C3 · `IDEA.md` §6 · `finetune/README.md` en `feature/finetune-colab`
- **Depends on:** HACK-003
- **Paths:** finetune/, tests/test_export_dataset.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - trae `finetune/` y `tests/test_export_dataset.py` de la rama `feature/finetune-colab`, sin el backend genérico que viene apilado en esa rama
  - `export_dataset.py` usa el `data/split.json` oficial de HACK-003 y nunca exporta imágenes test
  - el resultado del LoRA (base vs LoRA) se reporta aparte de la comparación v1/v2 y, si da tiempo, sobre el mismo test sellado con `eval/score.py`
- **Tests:** test_only_dev_images_are_exported, test_existing_split_is_respected, test_rejects_overlapping_split
- **Verify:** `uv run python -m pytest -q tests/test_export_dataset.py`
- **Next step:** `git checkout origin/feature/finetune-colab -- finetune/ tests/test_export_dataset.py` en el worktree de la tarea

## HACK-015 · Segunda generación: v2 aprende y genera v3

- **Type:** feature
- **Priority:** P1
- **Human:** Jeaneth
- **Estimate:** 30 min
- **Rubric / Spec:** C3 ("si el sucesor vuelve a aprender, mostrar qué se acumuló")
- **Depends on:** HACK-009
- **Paths:** loop.py, versions/v3/, tests/test_generations.py
- **Freeze-Allowed:** no
- **Acceptance:**
  - `loop.py --generations 2` corre v2 en dev, audita, y genera `versions/v3/` con las lecciones heredadas más las nuevas
  - v1, v2 y v3 corren sobre el mismo lote test con el mismo presupuesto; el reporte muestra qué lecciones se acumularon por generación
- **Tests:** v3_keeps_inherited_lessons, v3_adds_only_dev_evidence_lessons, all_generations_share_budget
- **Verify:** `uv run pytest -q tests/test_generations.py`
- **Next step:** reusar el ciclo de HACK-009 con `versions/v2/` como punto de partida

## HACK-016 · Landing explicativa antes de la demo (Syd)

- **Type:** demo
- **Priority:** P0
- **Human:** Syd
- **Estimate:** 40 min
- **Rubric / Spec:** C1, C4 · `IDEA.md` §1, §2, §5
- **Depends on:** None
- **Uses contract:** HACK-010
- **Paths:** demo/index.html, demo/assets/
- **Freeze-Allowed:** yes
- **Acceptance:**
  - `demo/index.html` es lo primero que ve el jurado: el problema en una frase, quién se beneficia, el loop falla → lección → sucesor en tres pasos, y el resultado v1 vs v2 con números reales de `demo/summary.json`
  - un botón lleva a la demo (`demo/report.html`)
  - abre sin servidor; el estilo y la herramienta los decide Syd (la skill `landing-story` sirve de guía de contenido, no de diseño)
- **Test-First:** no (página de presentación; la valida Syd en el navegador)
- **Verify:** `test -s demo/index.html && grep -q report.html demo/index.html`
- **Next step:** hablar con Syd del estilo y armar la estructura con números de ejemplo marcados como tales hasta que exista `summary.json`

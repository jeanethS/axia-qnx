# Resultados para el demo

Vista provisional para revisar números; el front del demo es otro. Los números salen de `eval.score` (macro-F1 del lote).

Generados con `demo/report.py` sobre subconjuntos de `runs/`:

- `test60.html` / `test60.md`: `oai-tpl60-*`, `oai-llm60-*` y `baseline-constante.jsonl` (gpt-4.1-mini, 20 dev, 60 test, 3 seeds).
- `test20.html` / `test20.md`: `oai-tpl-*`, `oai-llm-*`, `oai-cal-*` y la base (20 dev, 20 test, 3 seeds).

Para regenerar: copiar esos archivos a una carpeta y correr `uv run python demo/report.py --runs <carpeta> --out <salida>`.
Qué se presenta y por qué: `docs/preregistro-v2.md`.

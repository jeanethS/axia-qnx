# Arquitectura

Cómo se arma lo que describe `docs/spec.md`.

## Flujo

```
data/raw (Kaggle, CC0) --> data/build.py --> data/split.json (dev/test fijo)
                                         --> data/labels.jsonl (imagen -> clases de daño)
data/precios.csv --> data/split.json (filas dev / filas test)

        estandar.json (vacío en v1)
               |
               v
fotos --> inspector/run.py  --> {hallazgos: [(pieza, daño, confianza)], descuento}
          (prompt de versions/vN/)        |
               |                          v
               |                 pricing.py: tabla dev o precio propuesto
               v
          eval/score.py  --> runs/*.jsonl
               |
     (solo dev) v
          learn/audit.py  --> lecciones nuevas --> estandar.json (tope 2k tokens)
                                                       |
                                                       v
                                         build/generate.py --> versions/v2/
                                                       (prompt + checklist por zona + reglas de precio)
```

## Piezas

| Ruta | Qué hace | Lo escribe |
|---|---|---|
| `data/build.py` | Lee el dataset, saca presencia de las 8 clases por imagen, arma el split por hash | Equipo |
| `data/precios.csv` | Tabla pieza x daño x MXN con fuente | Equipo |
| `inspector/run.py` | Llama al modelo de visión con el prompt de `versions/vN/` y regresa JSON validado contra la lista cerrada de piezas y daños | Equipo |
| `inspector/pricing.py` | Precio por hallazgo: fila dev de la tabla, o pide al modelo una propuesta con las reglas del estándar | Equipo |
| `eval/score.py` | Macro-F1, recall por clase, MAE en MXN, tasa de cambio entre corridas, tokens; escribe `runs/` | Equipo, con tests |
| `eval/config.py` | Modelo, resolución, tope de tokens, semillas, umbral de `success`. Igual para todas las versiones | Equipo |
| `learn/audit.py` | Auditor: con predicción y etiquetas dev, escribe lecciones (`cuando`, `entonces`, `evidencia`) | El LLM solo produce JSON; el código lo guarda |
| `build/generate.py` | Builder: con `estandar.json` genera `versions/v2/` | El LLM solo produce archivos dentro de `versions/v2/` |
| `versions/v1/`, `versions/v2/` | Prompt, checklist y reglas de cada versión | v1 a mano, v2 generado |
| `demo/` | `report.py` lee `runs/` y escribe `summary.json`; `report.html` muestra caso, lección, antes/después, ablación; `index.html` es la landing | Syd |

Python. Key de OpenAI en `.env`.

## Framework de agentes: Strands Agents

Inspector, auditor y builder son agentes de [Strands Agents](https://strandsagents.com) (open source, Apache 2.0, de AWS), con el proveedor de OpenAI.

- Instalación: `strands-agents[openai]`. Requiere Python 3.10 o más.
- Modelo: `OpenAIModel(model_id=..., params={"max_tokens": ...})` desde `strands.models.openai`. `model_id` y `max_tokens` salen de `eval/config.py`, así que todas las versiones usan el mismo presupuesto.
- Salida: `agent.structured_output(Modelo, prompt)` con los modelos Pydantic de `core/schemas.py`. Si el JSON no valida, Strands lanza `StructuredOutputException` y la imagen cuenta como fallo, no se reintenta.
- Herramientas: funciones con `@tool`. El builder solo escribe con una herramienta que rechaza rutas fuera de `versions/v2/`.
- Por confirmar: cómo pasarle imágenes al agente. La documentación menciona contenido multimedia pero no muestra código. Si no sale rápido, el inspector llama al SDK de OpenAI directo detrás de la misma interfaz y auditor y builder siguen en Strands.

## Contratos

Salida del inspector:

```json
{"image_id": "dmg_0412",
 "findings": [{"part": "Headlight", "damage": "Broken part", "confidence": 0.8, "price_mxn": 3500, "price_source": "tabla"}],
 "discount_mxn": 3500}
```

Lección en `estandar.json`:

```json
{"id": "L07", "when": "faro con reflejo o fondo oscuro", "then": "buscar grietas finas antes de descartar Cracked",
 "evidence": ["dmg_0031", "dmg_0107"], "round": 1, "kind": "detect"}
```

`kind` es `detect` o `price`. `evidence` solo admite ids de dev; `audit.py` rechaza cualquier lección que cite un id de test.

Línea de `runs/`:

```json
{"run_id": "2026-11-09T15:10-v2-s2", "task_id": "dmg_0412", "split": "test", "version": "v2",
 "ablation": null, "seed": 2, "macro_f1": 0.67, "success": true, "price_mae_mxn": null,
 "tokens": 2100, "cost_usd": 0.004, "duration_s": 3.1, "human_intervention": null}
```

`ablation` trae el id de la lección neutralizada, o `null`. `human_intervention` es `null` si todo lo hizo el sistema, o qué hizo el equipo y en qué paso (la rúbrica pide distinguirlo).

## Aislamiento del evaluador

- Ningún LLM ejecuta shell ni escribe fuera de `estandar.json` y `versions/v2/`. Lo que regresa lo guarda nuestro código.
- `labels.jsonl` de test y las filas de precio de test solo las abre `eval/score.py`.
- `tests/test_score.py` fija las métricas con casos a mano que escribe o aprueba Gio.
- Si cambian `split.json`, `labels.jsonl` o `eval/`, se repiten todas las corridas.

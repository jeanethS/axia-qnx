# Arquitectura

Complementa `docs/spec.md`. Aquí va cómo se arma, no por qué.

## Flujo de producto (demo)

```
fotos del celular --> scan/vision.py --> ficha {make, model, year, km, daños}
                                              |
                                      elegible? (año >= 2012, km < 160,000)
                                              |
                                      agent/predict.py o generated/v2
                                              |
                                      top5 + checklist
                                              |
                                      eval/policy.py --> LTV % (tope 65%) x valor = monto (tope $600k)
```

## Flujo de evaluación y aprendizaje

```
                    data/raw (NHTSA)
                          |
                    data/build.py
                          |
            tasks/dev.jsonl    tasks/test.jsonl      (split fijo, versionado)
                 |                   |
   +-------------+---------+         |
   |                       |         |
   v                       |         v
agent/predict.py  <-- playbook/current.json  (solo lectura para el agente)
   |                       ^
   v                       |
eval/score.py  ----->  learn/reflect.py   (solo recibe resultados dev)
   |                       |
   v                       v
runs/*.jsonl         playbook/rN.json
                           |
                     build/generate.py   (builder, solo lee playbook + errores dev)
                           |
                           v
                 generated/v2/scorer.py
                 generated/v2/checklist.py
                           |
                     eval/score.py  -->  runs/*.jsonl  -->  demo/
```

## Componentes

| Ruta | Qué hace | Quién lo escribe |
|---|---|---|
| `data/build.py` | Baja quejas NHTSA por vehículo, normaliza componentes a la taxonomía, calcula distribución, asigna split por hash | Equipo |
| `tasks/{dev,test}.jsonl` | Una línea por vehículo: `id, make, model, year, km, truth` (truth solo lo lee el evaluador) | `data/build.py`, una vez |
| `scan/vision.py` | Fotos a ficha con un modelo de visión de OpenAI. Solo demo | Equipo |
| `eval/policy.py` | Riesgo a LTV con la tabla de severidad fija. Lo usan producto y evaluador | Equipo, con tests |
| `agent/predict.py` | v1: un LLM recibe ficha + playbook (vacío o no) y regresa top 5 de la taxonomía en JSON | Equipo |
| `eval/score.py` | Calcula recall@5 ponderado, costo y duración; escribe `runs/` | Equipo, con tests |
| `learn/reflect.py` | Lee errores de una ronda dev, propone lecciones, las fusiona en el playbook respetando el tope de tamaño | Equipo; el LLM solo escribe `playbook/` |
| `build/generate.py` | Builder: con el playbook y la tabla de errores dev genera código de v2 | Equipo; el LLM solo escribe `generated/` |
| `generated/v2/` | Sistema nuevo: scorer determinista y generador de checklist | Builder |
| `demo/` | Lee `runs/` y grafica v1 vs rondas vs v2 | Equipo |

Python, un solo `requirements.txt`. OpenAI vía SDK oficial, key en `.env`.

## Contratos

Ficha de entrada del agente:

```json
{"id": "nissan-versa-2016", "make": "NISSAN", "model": "VERSA", "year": 2016, "km": 95000}
```

Salida del agente o de v2:

```json
{"top5": [["POWER TRAIN", 0.35], ["ENGINE", 0.2], ["AIR BAGS", 0.15], ["ELECTRICAL SYSTEM", 0.1], ["BRAKES", 0.08]],
 "checklist": ["Revisar respuesta de CVT en arranque en pendiente", "..."]}
```

`eval/policy.py` agrega `risk` y `ltv_pct` a esa salida. El agente no calcula LTV.

Entrada del playbook (`playbook/current.json`):

```json
{"rules": [{"id": "r12", "when": "NISSAN, 2013-2018, CVT", "then": "POWER TRAIN primero", "evidence": ["nissan-sentra-2015"], "round": 2}]}
```

`evidence` solo puede listar ids de dev. `reflect.py` rechaza la regla si aparece un id de test.

Línea de `runs/<fecha>-<version>-<seed>.jsonl`:

```json
{"run_id": "2026-11-09T14:05-v1-s1", "task_id": "nissan-versa-2016", "split": "test",
 "version": "v1", "round": 0, "seed": 1, "recall5": 0.58, "ltv_err": 0.04, "success": false,
 "tokens": 1830, "cost_usd": 0.0021, "duration_s": 2.4}
```

`version` es `v1`, `v1+pbN` (v1 con playbook de la ronda N) o `v2`.

## Aislamiento del evaluador

- Los agentes LLM nunca ejecutan shell ni escriben archivos directo. Regresan JSON o texto, y el código del equipo lo guarda en `playbook/` o `generated/`. No hay otra ruta de escritura.
- `generated/v2/` se importa y corre en un subproceso con timeout. No recibe `truth`.
- `eval/test_score.py` fija el cálculo de recall@5 y de la política de LTV con casos a mano. Corre antes de cada sesión de evaluación.
- `tasks/*.jsonl` y `eval/` no cambian después de la primera corrida registrada. Si cambian, todas las corridas se repiten.

## Presupuesto igual

- `MAX_TOKENS_PER_TASK` y modelo son una constante en `eval/config.py`, compartida por todas las versiones.
- v2 determinista gasta 0 tokens en inferencia. El costo del builder (una vez) se reporta aparte y se amortiza por tarea en la demo, para que la comparación sea honesta.

## Orden de construcción

1. `data/build.py` + split + `eval/score.py` con su test. Sin esto no hay números.
2. `agent/predict.py` v1 y una corrida en test: primera versión simple antes de las 14:00.
3. `learn/reflect.py` y rondas dev con checkpoints en test.
4. `build/generate.py` y v2.
5. `scan/vision.py` + `demo/`.

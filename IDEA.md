# IDEA · Inspector que aprende

> Challenge: Self-Improving AI Systems · Event: Kavak × OpenAI × Primero AI Hackathon, 9 nov 2026, Capital Reforma, CDMX. Tags: **[Decided]** · **[Recommended]** · **[To validate]**.
> Fuente de verdad técnica: `docs/spec.md` (qué y cómo se mide) y `docs/architecture.md` (piezas y contratos). Reglas del evento, rúbrica y guion: `.uak/PROJECT.md`.
> §4 → tareas verticales · §6 → contrato · §7 → spikes · §8 → criterios de aceptación.

## 0. Name and brand
- Name: **Inspector que aprende** · repo: `deus-ex-machina` · tagline: *la inspección que no se equivoca dos veces igual*. **[Recommended]**
- Look: lo define Syd (frontend, landing y pitch). Este documento no fija dirección visual.

## 1. One line
Para **el equipo de inspección de Kavak**, cuyo dictamen sobre un auto cambia según quién inspecciona y qué día es, **Inspector que aprende** detecta daños en fotos, les pone precio y convierte cada error en una regla del estándar que hereda la siguiente versión, a diferencia del checklist fijo de hoy. **[Decided]**

Edge sobre otros equipos: no mostramos un detector de daños, sino un **estándar de calidad que se reescribe solo con evidencia** y cuya mejora se mide sobre casos que el sistema nunca vio, con ablación que prueba que la mejora viene de la lección.

## 2. Problem (nota del equipo)
Hoy un mecánico toma fotos, llena un checklist y deja evidencia para decidir si **comprar** el auto, **dar crédito** o **aceptar el trade-in**. El problema central es **definir y mantener un estándar de calidad consistente en el tiempo**.

Tres niveles, en orden de prioridad **[Decided]**:
1. ¿El modelo identifica el estado del auto de forma **consistente**? → núcleo del hackathon.
2. ¿Ese estado sirve para decidir crédito o descuento? → lo cubre el **precio por renglón y el descuento total**. El modelo de crédito queda fuera; se cuenta en el pitch.
3. ¿Mejor hardware de captura (cámaras)? → **última prioridad**. Solo el extra de LiDAR al final (§4 paso 8).

Estrategia **[Decided]**: el loop más pequeño posible, **cerrado por completo** (evidencia → detección → corrección → mejora), y muchas iteraciones entre sistemas.

## 3. Users
| Persona | Moment | Need | Flow step |
|---|---|---|---|
| Inspector de Kavak | Recibe un auto para compra, crédito o trade-in | Saber qué daños tiene y cuánto descontar, sin depender de quién inspecciona | 1 |
| Líder de calidad | Dos inspecciones del mismo auto no coinciden | Un estándar que mejora solo, con cada regla auditable hasta su evidencia | 2–6 |
| Analista de crédito | Decide cuánto prestar sobre el auto | Un descuento en MXN consistente y explicable por renglón | 1, 5 |

## 4. Demo case
**El loop mínimo de la nota del equipo**: *el agente 1 no ve que el limpiaparabrisas está roto; el agente 2 lo detecta y propone descontar $2,000; el sistema se automejora.*

Traducido a nuestro dataset (no tiene limpiaparabrisas entre sus 21 piezas): una imagen **dev** donde **v1 no ve un daño** (por ejemplo, faro estrellado: `Headlight · Cracked`). El **auditor** lo detecta contra la etiqueta, guarda la lección con su evidencia y el precio. **v2** lo encuentra y le pone precio. Luego se ve la misma clase de daño en imágenes **test** que nadie usó para aprender. **[To validate]** qué imagen exacta: se escoge después de la primera corrida real de v1, entre las fallas más claras.

## 5. Demo flow
| # | User does | Sees on screen | API | Prio |
|---|---|---|---|---|
| 0 | Abre la demo | **Landing**: el problema en una frase, el loop falla → lección → sucesor y el resultado v1 vs v2; botón a la demo | `demo/index.html` | P0 |
| 1 | Sube las fotos de un auto | Hallazgos (pieza, daño, confianza), precio por renglón y descuento total en MXN | `inspector/run.py` | P0 |
| 2 | Abre el resultado de v1 en el caso demo | El daño que se le pasó, marcado contra la etiqueta | `eval/score.py` | P0 |
| 3 | Abre la lección | `versions/estandar.json`: regla nueva (`when`/`then`), su evidencia dev y la ronda | `learn/audit.py` | P0 |
| 4 | Corre v2 | **Wow:** v2 encuentra el daño y le pone precio; se señala qué parte de `versions/v2/` cambió por la lección | `build/generate.py` → `versions/v2/` | P0 |
| 5 | Compara | v1 vs v2 en los **mismos casos test**: macro-F1, recall por clase, consistencia, costo; media y rango de 3 corridas | `demo/` | P0 |
| 6 | Apaga la lección | La falla regresa (ablación con texto neutro del mismo largo) | `loop.py --ablate L07` | P0 |
| 7 | Sube un video de la vuelta a un auto | Reporte desde cuadros nítidos y consistencia del mismo daño entre cuadros | `inspector/video.py` | P1 |
| 8 | Escanea con iPhone Pro el auto que v2 marcó "pedir profundidad" | Malla LiDAR de la abolladura dudosa | `demo/lidar/` (Scaniverse/Polycam) | P2 |

- Wow en una frase: **el sistema escribió su propia regla y la siguiente versión ya no comete el error; si se la quitas, el error vuelve.** · segundos hasta el wow: 45.
- Plan B: las corridas reales ya hechas en `runs/` y un video del flujo completo. Si se cae la red o la API, la demo lee de ahí. Nunca resultados inventados.
- Guion de 3:00: `.uak/PROJECT.md` §Demo. Cierre: cómo usamos Codex (`docs/codex.md`).

## 6. Technical core: el loop de RSI
- Método **[Decided]**: modelo de visión con prompt + estándar → **inspector**; **auditor** que compara contra etiquetas dev y escribe lecciones; **builder** que genera v2 desde el estándar. Agentes con Strands Agents (`OpenAIModel`, salida Pydantic). El LLM **no** calcula la métrica ni el precio de tabla: eso es código.
- Lo que pide la rúbrica (C3), punto por punto:

| Pregunta del jurado | Nuestra respuesta |
|---|---|
| ¿Qué **señal** detectó la falla? | `eval/score.py` sobre dev: daño omitido (falso negativo por clase), daño inventado (falso positivo) o error de precio > umbral contra la tabla dev |
| ¿Cómo se **guardó** la lección? | `versions/estandar.json`: `id`, `when`, `then`, `evidence` (solo ids dev), `round`, `kind` (`detect` · `price`); tope de 2k tokens |
| ¿Cómo se **incorporó** al sucesor? | El builder genera `versions/v2/` (prompt, checklist por zona, reglas de precio) desde el estándar. v2 es un archivo generado y versionado, nunca una edición a mano |
| ¿Cómo se **aisló el efecto**? | Mismo modelo, resolución y tope de tokens para todas las versiones; 3 corridas; ablación por lección con texto neutro del mismo largo |
| ¿Qué se **acumuló**? | Si da tiempo, v2 vuelve a aprender en dev y genera v3; se muestran las lecciones heredadas + las nuevas (P1) |
| ¿Qué **sigue fallando**? | Recall por clase en test de la última versión; se nombran las clases que aún confunde |

- Validación honesta: dataset público con split fijo **antes** de la primera corrida; macro-F1 multietiqueta, recall por clase, MAE en MXN sobre filas de precio escondidas, consistencia entre corridas; nada se aprende de test.
- **Fine-tuning (extra, Gio)** **[Recommended]**: LoRA de Qwen3-VL-2B en Colab solo con imágenes dev (`finetune/`). Es otra forma de aprender (pesos en vez de reglas) y se reporta **aparte**, sobre el mismo test sellado, sin mezclarse con la comparación v1/v2 que usa el mismo modelo.

## 7. Data (contract in `core/schemas.py`)
| Entity | Key fields | Source (license) |
|---|---|---|
| Imagen de daño | `image_id`, clases presentes (de los polígonos) | Humans in the Loop, *Car parts and car damages*, Kaggle `humansintheloop/car-parts-and-car-damages` (CC0); espejo HF `DrBimmer/car-parts-and-damage-dataset` |
| Split | `sha256(nombre)[:8] % 100 < 60` → dev, si no test | `data/split.json`, versionado; la misma regla en `data/build.py` y `finetune/export_dataset.py` |
| Precio | `pieza, daño, costo_mxn, fuente` | `data/precios.csv`, **sintético**, ~60 filas, 70 % dev / 30 % test |
| Hallazgo | `part`, `damage`, `confidence`, `price_mxn`, `price_source` | salida del inspector |
| Lección | `id`, `when`, `then`, `evidence`, `round`, `kind` | `versions/estandar.json` |
| Corrida | `run_id`, `task_id`, `split`, `version`, `ablation`, `seed`, `macro_f1`, `success`, `price_mae_mxn`, `tokens`, `cost_usd`, `duration_s`, **`human_intervention`** | `runs/*.jsonl` |

`human_intervention` es `null` cuando todo lo hizo el sistema, o una frase de qué hizo el equipo y en qué paso. La rúbrica (C4) pide distinguir acciones del sistema de intervenciones del equipo.

## 8. AI and external APIs
| Use | Model/API [To validate] | Key owner | Fallback |
|---|---|---|---|
| Inspector y auditor (visión) | OpenAI, modelo con visión (fijado en `eval/config.py`) | `<por definir>` | Corridas grabadas en `runs/` |
| Builder de v2 | OpenAI vía Strands | `<por definir>` | v2 = v1 + estándar congelado |
| Fine-tuning (extra) | Qwen3-VL-2B + LoRA en Colab; Qwen local por Ollama como opción | Gio | Se omite del pitch si no corre |
| Descarga del dataset | Kaggle CLI | `<por definir>` | Espejo de Hugging Face, luego el formulario de Humans in the Loop |

## 9. Rubric → evidence
| Official criterion | Weight | Step/artifact that proves it |
|---|---|---|
| Impacto | 25 | Paso 5: v1 vs v2 en los mismos casos test (held-out), macro-F1, recall por clase, consistencia y qué sigue fallando |
| Aplicación de Codex | 25 | `docs/codex.md`: una línea por momento en que Codex construyó o arregló algo; cierre del pitch |
| Uso creativo de habilidades | 25 | Pasos 2–4 y §6: señal → lección → sucesor; lección concreta que cambia el comportamiento; v3 si da tiempo |
| Demostración y presentación | 25 | Pasos 1–6 en vivo: falla → decisión del sistema → resultado de v2; ablación; `human_intervention` visible |

## 10. Team and ownership
| Persona | Responsabilidad | Tareas |
|---|---|---|
| Gio (`G10hdz`) | **Evals** (lo más importante) y **fine-tuning**. Su prioridad: que todo el loop funcione de verdad y sea mostrable con corridas reales antes de cualquier extra. Todo lo de medición pasa por ella: define y aprueba métricas, casos a mano y reglas anti-trampa antes de que un agente implemente | HACK-004, HACK-014 |
| Syd (`syndeldebby`) | **Pitch, frontend y landing**. Ella decide cómo se ve y cómo se genera la UI. Las compuertas de UX/UI del kit (design lock, design-critic) **no aplican** aquí | HACK-010, HACK-011, HACK-016 |
| Jeaneth (`jeanethS`), capitana | Todo lo demás: esqueleto, contratos, datos, precios, inspector, auditor, builder, loop, video | HACK-001–003, HACK-005–009, HACK-012, HACK-015 |
| Joahan (`JoahanMorales`) | **LiDAR**: regla de "pedir profundidad" y escaneo con iPhone Pro | HACK-013 |

## 11. Scope
- Out: hardware propio de captura, WiFi, CT, modelo de crédito, cualquier aprendizaje desde test.
- Después de cerrar el loop de fotos (v1, lección, v2, ablación): video (P1) y LiDAR (P2, sin eval).
- **Nada simulado en pantalla**: todo lo que se ve sale de corridas reales; los Fakes solo viven en los tests. **Sintético**: la tabla de precios; mide consistencia con la tabla, no precisión comercial. No se marca en la interfaz; el pitch lo dice una vez y no afirmamos ahorros reales.
- Cero IA slop: nada de texto de relleno, emojis, gradientes decorativos ni números de ejemplo. Cada palabra y cada número en pantalla tiene fuente.
- UI language: español. Datos: solo públicos; nada de datos de Kavak en git (NDA).
- Anti-metas: mejora que solo aparece en dev o en una corrida; lecciones que citan imágenes test; v2 que gana con más tokens o más resolución; precio "aprendido" que es la fila test copiada.

## 12. Risks
| Riesgo | Plan B |
|---|---|
| Kaggle no deja bajar | Espejo de Hugging Face (ya probado por Gio en `finetune/`), luego el formulario de Humans in the Loop |
| v1 ya detecta casi todo y no hay curva | Enfocar el aprendizaje en clases que confunde (Flaking vs Paint chip, Dent vs Scratch) y en precio |
| Costo de API con 3 corridas × versiones | Muestra fija de 60 imágenes test, la misma para todos |
| Strands no pasa imágenes en 15 min | El inspector llama al SDK de OpenAI detrás de la misma interfaz; se anota en `docs/codex.md` |
| La tabla de precios es inventada | Fuente por fila; si un mentor de Kavak da números, se cambian y se re-corre |
| No llega el freeze (17:00) con todo | Lo mínimo para presentar: pasos 1–6 con corridas grabadas. Video, LiDAR, v3 y LoRA se recortan en ese orden |

Preguntas concretas para mentores: ¿qué daños pesan más en la decisión de compra/crédito? ¿Rangos reales de costo de reparación para corregir `precios.csv`?

## 13. Citable facts
| Fact | Source URL |
|---|---|
| Dataset CC0, 814 imágenes de daño, 8 clases, 21 piezas | https://humansintheloop.org/resources/datasets/car-parts-and-car-damages-dataset/ |
| Profeco 2025: 218 reclamaciones a Kavak, 85 conciliadas | El CEO, abril 2026 (vía resumen del equipo) **[To validate]** |

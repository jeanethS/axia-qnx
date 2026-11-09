# IDEA · Inspector que aprende

> Challenge: Self-Improving AI Systems · Event: Kavak x OpenAI x Primero AI Hackathon, 9 nov 2026, CDMX. Tags: **[Decided]** · **[Recommended]** · **[To validate]**.
> Detalle en `docs/spec.md` y `docs/architecture.md`.

## 0. Name and brand
- Name: Inspector que aprende · repo: deus-ex-machina · tagline: inspección de autos que no se le pasa lo mismo dos veces. **[Recommended]**

## 1. One line
Para **el equipo de inspección de Kavak**, cuya evaluación cambia según quién inspecciona y deja pasar daños, **Inspector que aprende** detecta daños en fotos, les pone precio y convierte cada error en una regla del estándar, a diferencia del checklist fijo de hoy. **[Decided]**

## 2. Users
| Persona | Moment | Need | Flow step |
|---|---|---|---|
| Inspector de Kavak | Recibe un auto para compra, crédito o trade-in | Saber qué daños tiene y cuánto descontar | 1-2 |
| Líder de calidad | Revisa por qué dos inspecciones del mismo auto no coinciden | Un estándar que mejora solo y se puede auditar | 3-5 |

## 3. Demo case
Una imagen de dev donde v1 no ve un daño (por ejemplo, faro estrellado). El auditor lo detecta, guarda la lección, v2 lo encuentra y pone precio. Luego la misma clase de daño en imágenes test que nadie usó para aprender. **[To validate]** cuál imagen, se escoge después de la primera corrida de v1.

## 4. Demo flow
| # | User does | Sees on screen | API | Prio |
|---|---|---|---|---|
| 1 | Sube fotos de un auto | Hallazgos (pieza, daño), precio por renglón, descuento total | `inspector/run.py` | P0 |
| 2 | Abre el resultado de v1 en el caso demo | El daño que se le pasó, marcado contra la etiqueta | `eval/score.py` | P0 |
| 3 | Abre la lección | `estandar.json`: la regla nueva y su evidencia de dev | `learn/audit.py` | P0 |
| 4 | Corre v2 | **Wow:** v2 encuentra el daño y le pone precio | `versions/v2/` | P0 |
| 5 | Compara | v1 vs v2 en test, 3 corridas, macro-F1, consistencia, costo | `demo/` | P0 |
| 6 | Apaga la lección | La falla regresa (ablación) | `eval/score.py --ablate L07` | P1 |
| 7 | Sube un video de la vuelta a un auto | Reporte armado desde cuadros nítidos; mismo daño visto en varios cuadros, con su consistencia | `inspector/video.py` | P1 |
| 8 | Escanea con iPhone Pro el auto que v2 marcó con "pedir profundidad" | La malla LiDAR muestra la abolladura | Scaniverse / Polycam, sin API | P2 |

- Wow: el sistema escribió su propia regla y la siguiente versión ya no comete el error · segundos hasta el wow: 45. Plan B: corridas pregrabadas en `runs/`.

## 5. Technical core
- Método: modelo de visión con prompt + estándar; auditor que compara contra etiquetas dev y escribe lecciones; builder que genera v2 desde el estándar. El LLM no calcula la métrica ni el precio de tabla: eso es código.
- Validación: dataset público, split fijo dev/test, macro-F1 multietiqueta, recall por clase, 3 corridas, mismo presupuesto, ablación.

## 6. Data
| Entity | Key fields | Source (license) |
|---|---|---|
| Imagen de daño | image_id, clases presentes | Humans in the Loop, Car parts and car damages, Kaggle `humansintheloop/car-parts-and-car-damages` (CC0) |
| Precio | pieza, daño, costo_mxn, fuente | `data/precios.csv`, sintético, armado hoy |
| Lección | id, when, then, evidence, kind | `estandar.json` |
| Corrida | ver `docs/architecture.md` | `runs/*.jsonl` |

## 7. AI and external APIs
| Use | Model/API [To validate] | Key owner | Fallback |
|---|---|---|---|
| Inspector y auditor (visión) | OpenAI, modelo con visión | `<por definir>` | Corridas grabadas |
| Builder de v2 | OpenAI o Codex | `<por definir>` | v2 = v1 + estándar congelado |
| Descarga del dataset | Kaggle CLI | `<por definir>` | Formulario de Humans in the Loop |

## 8. Rubric → evidence
| Official criterion | Weight | Step/artifact that proves it |
|---|---|---|
| Impacto | 25 | Paso 5: macro-F1 y consistencia v1 vs v2 en test |
| Uso de Codex | 25 | `docs/codex.md`: momentos donde Codex construyó o arregló algo |
| Loop de aprendizaje | 25 | Pasos 2-4: falla, lección, sucesor que la hereda |
| Demo | 25 | Pasos 2-6 en vivo, con ablación |

## 9. Scope
Out: hardware propio, WiFi, CT, modelo de crédito, fine-tuning · Video (paso 7) y LiDAR (paso 8) solo después de cerrar el loop de fotos; LiDAR sin eval · Simulado: tabla de precios · UI language: español · Datos: solo públicos, nada de datos de Kavak en git.

## 10. Citable facts
| Fact | Source URL |
|---|---|
| Dataset CC0, 814 imágenes de daño, 8 clases | https://humansintheloop.org/resources/datasets/car-parts-and-car-damages-dataset/ |
| Profeco 2025: 218 reclamaciones a Kavak, 85 conciliadas | El CEO, abril 2026 (vía resumen del equipo) **[To validate]** |
